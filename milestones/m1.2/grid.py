"""Approximate Gauss–Krüger 38 (CGCS2000 hypothesis only).
Longitude/latitude treated as geodetic coordinates on the same ellipsoid.
No datum shift, no control points surveyed on the ground.
"""
import math

def project(p):
    """Approximate TM easting, northing at 114E (EPSG:4526 hypothesis)."""
    x,y = p
    if not (abs(x-114) < .2 and 22.8 < y < 23):
        raise ValueError('Outside phase I projection test extent')
    a, f = 6378137., 1/298.257222101
    e = f*(2-f)
    phi = math.radians(y)
    S,C = math.sin(phi), math.cos(phi)
    N = a/math.sqrt(1-e*S*S)
    T = math.tan(phi)**2
    A = math.radians(x-114)*C
    c = e/(1-e)*C*C
    M = a*((1-e/4-3*e**2/64-5*e**3/256-175*e**4/16384)*phi
           -(3*e/8+3*e**2/32+45*e**3/1024+105*e**4/4096)*math.sin(2*phi)
           +(15*e**2/256+45*e**3/1024+525*e**4/16384)*math.sin(4*phi)
           -(35*e**3/3072+175*e**4/12288)*math.sin(6*phi)
           +315*e**4/131072*math.sin(8*phi))
    east = 38500000+N*(A+(1-T+c)*A**3/6+(5-18*T+T*T+72*c-58*e/(1-e))*A**5/120)
    north = M+N*math.tan(phi)*(A*A/2+(5-T+9*c+4*c*c)*A**4/24+
                             (61-58*T+T*T+600*c-330*e/(1-e))*A**6/720)
    return (east,north)


def lonlat(p):
    """Invert the local forward projection and check round-trip error in metres."""
    lon, lat = 113.931, 22.886
    for _ in range(6):
        e, n = project((lon, lat))
        lon += (p.real - e) / 102600
        lat += (p.imag - n) / 110740
    result = [round(lon, 8), round(lat, 8)]
    if abs(complex(*project(result)) - p) > 0.002:
        raise ValueError("Projection round-trip failed")
    return result
