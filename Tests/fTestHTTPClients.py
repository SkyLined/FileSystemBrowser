import http.server, os, runpy, sys, tempfile, threading, urllib.parse;
from types import SimpleNamespace;
from unittest.mock import Mock, patch;

import mFileSystemItem, mHTTPClient;
from mHTTPClient import cClientException;
from mHTTPProtocol import cURL;
from foGetFavIconURLForHTTPClientsAndURL import foGetFavIconURLForHTTPClientsAndURL;

def fTestHTTPClients():
  asRequests = [];
  class cHandler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1";
    def do_GET(oSelf):
      asRequests.append(oSelf.path);
      sPath = urllib.parse.urlsplit(oSelf.path).path;
      if sPath == "/page":
        sbBody = b'<link rel="icon" href="/icon.ico">';
        sContentType = "text/html; charset=utf-8";
      elif sPath == "/absolute":
        sbBody = b'<link rel="shortcut icon" href="http://127.0.0.1:%d/icon.ico">' % oSelf.server.server_address[1];
        sContentType = "text/html; charset=utf-8";
      elif sPath == "/non-ascii":
        sbBody = b'<link rel="icon" href="/\xc3\xa9.ico">';
        sContentType = "text/html; charset=utf-8";
      elif sPath == "/default":
        sbBody = b"no icon link";
        sContentType = "text/html";
      elif sPath in ("/icon.ico", "/favicon.ico"):
        sbBody = b"icon";
        sContentType = "image/x-icon";
      else:
        oSelf.send_error(404);
        return;
      oSelf.send_response(200);
      oSelf.send_header("Content-Type", sContentType);
      oSelf.send_header("Content-Length", str(len(sbBody)));
      oSelf.end_headers();
      oSelf.wfile.write(sbBody);
    def log_message(oSelf, sFormat, *txArguments):
      pass;

  oServer = http.server.ThreadingHTTPServer(("127.0.0.1", 0), cHandler);
  oServer.daemon_threads = True;
  oThread = threading.Thread(target = oServer.serve_forever);
  oThread.start();
  try:
    sbBaseURL = b"http://127.0.0.1:%d" % oServer.server_address[1];
    oProxyURL = cURL.foFromBytesString(sbBaseURL);
    for bProxy in (False, True):
      oClient = (
        mHTTPClient.cClientUsingProxyServer(oProxyURL, n0zTransactionTimeoutInSeconds = 5) if bProxy else
        mHTTPClient.cClient(n0zTransactionTimeoutInSeconds = 5)
      );
      try:
        for (sbPath, sbExpectedIcon) in (
          (b"/page", b"/icon.ico"),
          (b"/absolute", b"/icon.ico"),
          (b"/default", b"/favicon.ico"),
          (b"/non-ascii", b"/favicon.ico"),
        ):
          oURL = cURL.foFromBytesString(sbBaseURL + sbPath);
          oIconURL = foGetFavIconURLForHTTPClientsAndURL([oClient], oURL);
          assert oIconURL.fsbSerialize() == sbBaseURL + sbExpectedIcon, oIconURL;
          asExpected = [sbPath.decode("ascii"), sbExpectedIcon.decode("ascii")];
          if bProxy:
            asExpected = [(sbBaseURL + sPath.encode("ascii")).decode("ascii") for sPath in asExpected];
          assert asRequests == asExpected, asRequests;
          asRequests.clear();
      finally:
        oClient.fStop();
        assert oClient.fbWait(5), "HTTP client did not stop";

    class cFailingClient:
      def fo0GetProxyServerURLForURL(oSelf, oURL):
        return None;
      def fo0GetResponseForURL(oSelf, oURL):
        raise cClientException("expected failure", dxDetails = {});
    oClient = mHTTPClient.cClient(n0zTransactionTimeoutInSeconds = 5);
    try:
      oIconURL = foGetFavIconURLForHTTPClientsAndURL(
        [cFailingClient(), oClient], cURL.foFromBytesString(sbBaseURL + b"/page"),
      );
      assert oIconURL.fsbSerialize() == sbBaseURL + b"/icon.ico";
    finally:
      oClient.fStop();
      assert oClient.fbWait(5), "HTTP client did not stop";

    oFailingIconClient = Mock();
    oFailingIconClient.fo0GetProxyServerURLForURL.return_value = oProxyURL;
    oFailingIconClient.fo0GetResponseForURL.side_effect = [
      SimpleNamespace(uStatusCode = 404),
      cClientException("expected favicon failure", dxDetails = {}),
    ];
    assert foGetFavIconURLForHTTPClientsAndURL(
      [oFailingIconClient], cURL.foFromBytesString(sbBaseURL + b"/page"),
    ) is None;
    assert oFailingIconClient.fo0GetResponseForURL.call_count == 2;
  finally:
    oServer.shutdown();
    oServer.server_close();
    oThread.join(5);
    assert not oThread.is_alive(), "HTTP test server did not stop";

  import cFileSystemTreeNode;
  sProgramPath = os.path.join(os.path.dirname(os.path.dirname(__file__)), "FileSystemBrowser.py");
  with tempfile.TemporaryDirectory(prefix = "filesystembrowser-http-test-") as sFolderPath:
    with patch.object(sys, "argv", [sProgramPath, "--http-timeout=3", "--http-direct", "--http-proxy=localhost:8080", sFolderPath]), \
         patch.object(mHTTPClient, "cClient") as cDirect, \
         patch.object(mHTTPClient, "cClientUsingProxyServer") as cProxy, \
         patch.object(mFileSystemItem, "cFileSystemItem") as cItem:
      cItem.return_value.fbIsFolder.return_value = False;
      cItem.return_value.sPath = sFolderPath;
      try:
        runpy.run_path(sProgramPath, run_name = "__main__");
      except SystemExit as oException:
        assert oException.code == 2, oException.code;
      else:
        raise AssertionError("Invalid root folder did not terminate");
      cDirect.assert_called_once_with(n0zTransactionTimeoutInSeconds = 3.0);
      assert cProxy.call_args.args[0].fsbSerialize() == b"http://localhost:8080/";
      assert cProxy.call_args.kwargs == {"n0zTransactionTimeoutInSeconds": 3.0};
      cDirect.return_value.fStop.assert_called_once_with();
      cDirect.return_value.fWait.assert_called_once_with();
      cProxy.return_value.fStop.assert_called_once_with();
      cProxy.return_value.fWait.assert_called_once_with();
