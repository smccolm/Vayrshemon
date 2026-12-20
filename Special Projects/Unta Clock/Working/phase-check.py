import astropy
from astropy.time import Time
from astropy.coordinates import get_body,get_sun,TETE
from astropy.utils import iers
import astropy.units as u
import numpy as np,json
from pathlib import Path
iers.conf.auto_download=False
data=json.loads(Path('ephemeris-check.json').read_text())
r=data.pop('readings')
dates=Time([item['utc'] for item in r],scale='utc')
frame=TETE(obstime=dates)
moon=get_body('moon',dates).transform_to(frame)
sun=get_sun(dates).transform_to(frame)
sep=moon.separation(sun).rad
tilt=-90-moon.position_angle(sun).deg
phase=np.arctan2(sun.distance.au*np.sin(sep),moon.distance.au-sun.distance.au*np.cos(sep))
error=np.abs(50*(1+np.cos(phase))-100*np.array([item['k'] for item in r]))
angle=np.abs((tilt-np.array([item['tilt'] for item in r])+180)%360-180)
data.update(reference='Astropy '+astropy.__version__+' built-in ephemeris',days=len(r),medianIlluminationErrorPP=np.median(error),maximumIlluminationErrorPP=error.max(),maxTiltErrorDeg=angle.max(),maxAreaErrorPP=max(abs(t['k']-v) for t in data['tests'] for v in t['illuminationFromPath'])*100)
print(data['maximumIlluminationErrorPP'],data['maxTiltErrorDeg'],data['maxAreaErrorPP'])
assert error.max()<.05 and angle.max()<1
Path('phase-test.json').write_text(json.dumps(data,indent=2))
