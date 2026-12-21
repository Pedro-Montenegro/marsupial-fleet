#!/usr/bin/env python3
"""Mede o yaw do lidar em relacao a frente do robo a partir de um rosbag.
Uso: source /opt/ros/humble/setup.bash; python3 tools/medir_yaw_lidar_bag.py <pasta_do_bag>
O bag precisa de /scan, /odometry/filtered, /wheel/odom e /cmd_vel, com trechos andando
reto para frente e de re. Na lista final, a ultima coluna e a direcao do movimento vista
pelo laser: yaw do lidar = -(essa direcao) andando para frente (ou 180 - ela, de re)."""
import sys, math, numpy as np
import rosbag2_py
from rclpy.serialization import deserialize_message
from rosidl_runtime_py.utilities import get_message
r = rosbag2_py.SequentialReader()
r.open(rosbag2_py.StorageOptions(uri=sys.argv[1], storage_id="sqlite3"), rosbag2_py.ConverterOptions("cdr", "cdr"))
types = {t.name: t.type for t in r.get_all_topics_and_types()}
want = ["/scan", "/odometry/filtered", "/wheel/odom", "/cmd_vel"]
D = {k: [] for k in want}
def yaw(q): return math.atan2(2*(q.w*q.z+q.x*q.y), 1-2*(q.y*q.y+q.z*q.z))
while r.has_next():
    t, data, ts = r.read_next()
    if t not in want: continue
    m = deserialize_message(data, get_message(types[t])); s = ts*1e-9
    if t == "/scan": D[t].append((s, m.angle_min, m.angle_increment, np.array(m.ranges)))
    elif t == "/cmd_vel": D[t].append((s, m.linear.x, m.angular.z))
    else: p = m.pose.pose; D[t].append((s, p.position.x, p.position.y, yaw(p.orientation)))
for k in want: print(k, len(D[k]))
cmd = np.array(D["/cmd_vel"]); ekf = np.array(D["/odometry/filtered"]); wh = np.array(D["/wheel/odom"])
T0 = D["/scan"][0][0]
def scan_at(t):
    s = min(D["/scan"], key=lambda s: abs(s[0]-t)); ang = s[1]+s[2]*np.arange(len(s[3])); rr = s[3]
    ok = np.isfinite(rr) & (rr > 0.15) & (rr < 6); return np.c_[rr[ok]*np.cos(ang[ok]), rr[ok]*np.sin(ang[ok])]
def pose_at(A, t):
    i = np.searchsorted(A[:, 0], t); i = min(max(i, 0), len(A)-1); return A[i]
def icp(A, B, it=50):
    R = np.eye(2); tt = np.zeros(2); A2 = A[::2]
    for _ in range(it):
        Bt = B @ R.T + tt
        d = ((Bt[:, None, :]-A2[None, :, :])**2).sum(-1); j = d.argmin(1); dm = np.sqrt(d[np.arange(len(Bt)), j])
        m = dm < max(0.05, np.percentile(dm, 70)); P, Q = Bt[m], A2[j[m]]
        pc, qc = P.mean(0), Q.mean(0); U, S, Vt = np.linalg.svd((P-pc).T @ (Q-qc)); Ri = Vt.T @ U.T
        if np.linalg.det(Ri) < 0: Vt[1] *= -1; Ri = Vt.T @ U.T
        tt = Ri @ tt + qc - Ri @ pc; R = Ri @ R
    return math.atan2(R[1, 0], R[0, 0]), tt, float(np.mean(dm[m]))
# janelas curtas (0.8 s) ao longo do bag, ICP vs EKF vs rodas
o = 0.31; res = []
ts = np.arange(D["/scan"][0][0]+1, D["/scan"][-1][0]-1, 0.8)
for ta in ts:
    tb = ta+0.8
    c = cmd[(cmd[:, 0] >= ta) & (cmd[:, 0] <= tb)]
    if len(c) == 0: continue
    e0, e1 = pose_at(ekf, ta), pose_at(ekf, tb); w0, w1 = pose_at(wh, ta), pose_at(wh, tb)
    dth_e = math.atan2(math.sin(e1[3]-e0[3]), math.cos(e1[3]-e0[3]))
    dth_w = math.atan2(math.sin(w1[3]-w0[3]), math.cos(w1[3]-w0[3]))
    dl_w = math.hypot(w1[1]-w0[1], w1[2]-w0[2])
    th, t, err = icp(scan_at(ta), scan_at(tb))
    if err > 0.03: continue
    # yaw do laser, so com translacao significativa
    psi = None
    if np.hypot(*t) > 0.08:
        best = None
        for p in np.radians(np.arange(-90, 90, 0.25)):
            cc, ss = math.cos(p), math.sin(p); dl = np.array([cc*t[0]-ss*t[1], ss*t[0]+cc*t[1]])
            db = dl - np.array([o*(math.cos(th)-1), o*math.sin(th)])
            ae = abs(math.atan2(math.sin(math.atan2(db[1], db[0])-th/2), math.cos(math.atan2(db[1], db[0])-th/2)))
            if best is None or ae < best[0]: best = (ae, p, np.hypot(*db))
        psi = math.degrees(best[1]); dist = best[2]
    mv = math.degrees(math.atan2(t[1], t[0])); res.append((ta-T0, math.degrees(th), math.degrees(dth_e), math.degrees(dth_w), psi, np.hypot(*t), dl_w, c[:, 1].mean(), c[:, 2].mean(), mv))
R = np.array([[x if x is not None else np.nan for x in r] for r in res])
print(f"janelas validas: {len(R)}")
gir = R[np.abs(R[:, 1]) > 3]
if len(gir):
    print(f"GIRO: soma |lidar| {np.abs(gir[:,1]).sum():.0f} deg, soma |EKF| {np.abs(gir[:,2]).sum():.0f} deg -> EKF/lidar = {np.abs(gir[:,2]).sum()/np.abs(gir[:,1]).sum():.2f}; rodas/lidar = {np.abs(gir[:,3]).sum()/np.abs(gir[:,1]).sum():.2f}")
    print(f"  sinais iguais lidar x EKF: {np.mean(np.sign(gir[:,1])==np.sign(gir[:,2]))*100:.0f}%")
fr = R[(R[:, 5] > 0.08) & (np.abs(R[:, 1]) < 4) & ~np.isnan(R[:, 4])]
if len(fr):
    w = fr[:, 5]
    print(f"FRENTE: {len(fr)} janelas, yaw do laser: mediana {np.median(fr[:,4]):+.1f}, media ponderada {np.sum(w*fr[:,4])/w.sum():+.1f} deg (quartis {np.percentile(fr[:,4],25):+.1f} .. {np.percentile(fr[:,4],75):+.1f})")
    print(f"  distancia lidar {fr[:,5].sum():.2f} m vs rodas {fr[:,6].sum():.2f} m")
print("t  | icp_th | ekf_th | |t| | rodas | cmd_v | cmd_w | dir do movimento no laser (deg)")
for x in R:
    if x[5] > 0.06:
        print(f"{x[0]:5.1f} {x[1]:+6.1f} {x[2]:+6.1f} {x[5]:.2f} {x[6]:.2f} {x[7]:+.2f} {x[8]:+.2f}   {x[9]:+7.1f}")
