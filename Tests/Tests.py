import os, sys;
sModulePath = os.path.dirname(__file__);
sProductPath = os.path.dirname(os.path.abspath(sModulePath));
sys.path = [sModulePath, sProductPath] + [
  sPath for sPath in sys.path if sPath.lower() not in (sModulePath.lower(), sProductPath.lower())
];

from fTestDependencies import fTestDependencies;
fTestDependencies("--automatically-fix-dependencies" in sys.argv);
sys.argv = [s for s in sys.argv if s != "--automatically-fix-dependencies"];

from fTestHTTPClients import fTestHTTPClients;
from fTestOffline import fTestOffline;
fTestHTTPClients();
fTestOffline();
