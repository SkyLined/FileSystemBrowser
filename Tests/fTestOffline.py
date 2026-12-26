import os, subprocess, sys, tempfile, zipfile;

from cFileSystemTreeNode import cFileSystemTreeNode;
from mFileSystemItem import cFileSystemItem;
from mTreeServer import cTreeServer;

def fTestOffline():
  sProgramPath = os.path.join(os.path.dirname(os.path.dirname(__file__)), "FileSystemBrowser.py");
  with tempfile.TemporaryDirectory(prefix = "filesystembrowser-offline-test-") as sFolderPath:
    sSource = os.path.join(sFolderPath, "source");
    sOutput = os.path.join(sFolderPath, "output");
    os.mkdir(sSource);
    sBinary = os.path.join(sSource, "binary.bin");
    with open(sBinary, "wb") as oFile:
      oFile.write(b"first\0");
    sZip = os.path.join(sSource, "archive.zip");
    with zipfile.ZipFile(sZip, "w") as oZip:
      oZip.writestr("nested/image.png", b"zip image");

    oRoot = cFileSystemItem(sSource, bParseZipFiles = True);
    oNode = cFileSystemTreeNode(oRoot);
    assert oNode.sId == os.sep;
    assert cFileSystemTreeNode(cFileSystemItem(sBinary), oRoot).sId == os.sep + "binary.bin";
    try:
      cFileSystemTreeNode(cFileSystemItem(sFolderPath), oRoot);
    except AssertionError:
      pass;
    else:
      raise AssertionError("A node outside the root was accepted");
    oServer = cTreeServer("test", bOffline = True);
    oServer.fAppendChild(oNode);
    oNode.fRefreshTree(oServer, [], fProgressCallback = lambda oNode: None);
    assert oServer.doFile_by_sRelativeURL["/files/binary.bin"].fsbRead() == b"first\0";
    assert oServer.doFile_by_sRelativeURL["/files/archive.zip/nested/image.png"].fsbRead() == b"zip image";

    def fRunOffline():
      oProcess = subprocess.run(
        [sys.executable, "-B", sProgramPath, "--offline=" + sOutput, sSource],
        cwd = sFolderPath,
        capture_output = True,
        text = True,
        encoding = "utf-8",
        errors = "replace",
        timeout = 60,
      );
      assert oProcess.returncode == 0, (oProcess.stdout, oProcess.stderr);
    fRunOffline();
    with open(os.path.join(sOutput, "files", "binary.bin"), "rb") as oFile:
      assert oFile.read() == b"first\0";
    oZipItem = cFileSystemItem(os.path.join(sOutput, "files", "archive.zip", "nested", "image.png"), bParseZipFiles = True);
    assert oZipItem.fsbRead() == b"zip image";

    with open(sBinary, "wb") as oFile:
      oFile.write(b"updated\0");
    with open(os.path.join(sOutput, "obsolete.txt"), "wb") as oFile:
      oFile.write(b"obsolete");
    sObsoleteFolder = os.path.join(sOutput, "obsolete-folder");
    os.mkdir(sObsoleteFolder);
    with open(os.path.join(sObsoleteFolder, "obsolete.txt"), "wb") as oFile:
      oFile.write(b"obsolete");
    fRunOffline();
    with open(os.path.join(sOutput, "files", "binary.bin"), "rb") as oFile:
      assert oFile.read() == b"updated\0";
    assert not os.path.exists(os.path.join(sOutput, "obsolete.txt"));
    assert not os.path.exists(sObsoleteFolder);
