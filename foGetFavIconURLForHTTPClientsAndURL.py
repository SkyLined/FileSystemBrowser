import re;

from mHTTPClient import cClientException;
from mHTTPConnection import cConnectionException;
from mHTTPProtocol import cProtocolException;
from mTCPIPConnection import cTCPIPException;
try: # mSSL support is optional
  from mSSL import cSSLException;
except ModuleNotFoundError as oException:
  if oException.args[0] != "No module named 'mSSL'":
    raise;
  tcException = (
    cClientException,
    cConnectionException,
    cProtocolException,
    cTCPIPException,
  );
else:
  tcException = (
    cClientException,
    cConnectionException,
    cProtocolException,
    cTCPIPException,
    cSSLException,
  );

from foConsoleLoader import foConsoleLoader;
oConsole = foConsoleLoader();

from mColorsAndChars import *;

grFavIconLinkElement = re.compile(
  r'<link'
  r'(?:\s+\w+="[^"]+")*'
  r'\s+rel="(?:shortcut )?icon"'
  r'(?:\s+\w+="[^"]+")*'
  r'\s+href="([^"]+)"'
  r'\s*\/?>',
  re.I
);
gbDebug = False;

def foGetFavIconURLForHTTPClientsAndURL(aoHTTPClients, oURL):
  if len(aoHTTPClients) == 0:
    return None;
  for oHTTPClient in aoHTTPClients:
    # Load the page and see if there is a <link ... rel="icon" ... href="..."> element in it.
    o0ProxyServerURL = oHTTPClient.fo0GetProxyServerURLForURL(oURL);
    oConsole.fStatus(*(
      ["Requesting ", COLOR_INFO, str(oURL), COLOR_NORMAL] +
      ([" through ", COLOR_INFO, str(o0ProxyServerURL), COLOR_NORMAL] if o0ProxyServerURL else []) +
      [" to look for favicon..."]
    ));
    try:
      o0Response = oHTTPClient.fo0GetResponseForURL(oURL);
    except tcException as oException:
      if gbDebug:
        oConsole.fOutput(
          COLOR_WARNING, CHAR_WARNING,
          COLOR_NORMAL, " Requesting ",
          COLOR_INFO, str(oURL),
          [
            COLOR_NORMAL, " through ",
            COLOR_INFO, str(o0ProxyServerURL),
          ] if o0ProxyServerURL else [],
          COLOR_NORMAL, " failed: ",
          COLOR_INFO, str(oException),
          COLOR_NORMAL, "!",
        );
      continue; # This HTTP client cannot retreive the page; try the next client.
    assert o0Response is not None, \
        "HTTP client failed to generate a response!"; # This can only happen if the client is stopping and we control the client and should not have stopped it.
    oResponse = o0Response;
    # See if there is a "/favicon.ico" on the server.
    oFavIconLinkElementMatch = None;
    if oResponse.uStatusCode == 200 and (oResponse.sb0MediaType or b"").lower() == b"text/html":
      try:
        oFavIconLinkElementMatch = grFavIconLinkElement.search(oResponse.fsGetDecodedAndDecompressedBody());
      except cProtocolException as oException:
        oConsole.fOutput(COLOR_WARNING, CHAR_WARNING, COLOR_NORMAL, " Cannot decode page from ", COLOR_INFO, str(oURL), COLOR_NORMAL, ": ", COLOR_INFO, str(oException));
    oFavIconURL = oURL.foFromRelativeBytesString(b"/favicon.ico");
    if oFavIconLinkElementMatch is not None:
      try:
        sbFavIconURL = oFavIconLinkElementMatch.group(1).encode("ascii");
        oFavIconURL = oURL.foFromAbsoluteOrRelativeBytesString(sbFavIconURL);
      except (UnicodeEncodeError, cProtocolException):
        oConsole.fOutput(
          COLOR_WARNING, CHAR_WARNING,
          " ",
          COLOR_INFO, str(oURL),
          COLOR_NORMAL, " refers to an invalid or non-ASCII favicon URL: ",
          COLOR_INFO, repr(oFavIconLinkElementMatch.group(1)),
          COLOR_WARNING, "!",
        );
    # See if there is a "/favicon.ico" on the server.
    oConsole.fStatus(
      COLOR_BUSY, CHAR_BUSY, 
      COLOR_NORMAL, " Requesting ",
      COLOR_INFO, str(oFavIconURL),
      [
        COLOR_NORMAL, " through ",
        COLOR_INFO, str(o0ProxyServerURL),
      ] if o0ProxyServerURL else [],
      COLOR_NORMAL, " to check favicon...",
    );
    try:
      o0Response = oHTTPClient.fo0GetResponseForURL(oFavIconURL);
    except tcException as oException:
      oConsole.fOutput(
        COLOR_WARNING, CHAR_WARNING,
        COLOR_NORMAL, " Cannot retrieve ",
        COLOR_INFO, str(oURL),
        [
          COLOR_NORMAL, " through ",
          COLOR_INFO, str(o0ProxyServerURL),
        ] if o0ProxyServerURL else [],
        COLOR_NORMAL, ": ",
        COLOR_INFO, str(oException),
        COLOR_NORMAL, "!",
      );
      return None;
    assert o0Response is not None, \
        "HTTP client failed to generate a response!"; # This can only happen if the client is stopping and we control the client and should not have stopped it.
    oResponse = o0Response;
    if oResponse.uStatusCode != 200:
      oConsole.fOutput(
        COLOR_WARNING, CHAR_WARNING,
        COLOR_NORMAL, " Cannot retrieve ",
        COLOR_INFO, str(oURL),
        COLOR_NORMAL, ": the server responded with ",
        COLOR_INFO, "HTTP ", str(oResponse.uStatusCode), " ", str(oResponse.sbReasonPhrase, 'latin1'),
        COLOR_NORMAL, "!"
      );
      return None;
    else:
      if gbDebug:
        oConsole.fOutput(
          COLOR_INFO, CHAR_INFO,
          COLOR_NORMAL, " FavIcon URL for ",
          COLOR_INFO, str(oURL),
          COLOR_NORMAL, ": ",
          COLOR_INFO, str(oFavIconURL),
          COLOR_NORMAL, ".",
        );
      return oFavIconURL;
  oConsole.fOutput(
    COLOR_WARNING, CHAR_WARNING,
    COLOR_NORMAL, " Cannot retrieve ",
    COLOR_INFO, str(oURL),
    COLOR_NORMAL, " through any HTTP client.",
  );
  return None;