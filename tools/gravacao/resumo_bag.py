import sys, rosbag2_py, collections, json
from rclpy.serialization import deserialize_message
from rosidl_runtime_py.utilities import get_message
r=rosbag2_py.SequentialReader(); r.open(rosbag2_py.StorageOptions(uri=sys.argv[1],storage_id="sqlite3"),rosbag2_py.ConverterOptions("cdr","cdr"))
T={t.name:t.type for t in r.get_all_topics_and_types()}
n=collections.Counter(); ult={}; gap=collections.Counter(); O=collections.defaultdict(list); C=[]; K=[]; t0=None; tel=None
while r.has_next():
    k,d,t=r.read_next(); t*=1e-9; t0=t0 or t
    n[k]+=1
    if k in ult: gap[k]=max(gap[k],t-ult[k])
    ult[k]=t
    if k in ("/cmd_vel","/wheel/odom","/ground_truth/odom","/clock","/drive/telemetry"):
        m=deserialize_message(d,get_message(T[k]))
        if k=="/cmd_vel": C.append((t,m.linear.x,m.angular.z))
        elif k=="/clock": K.append((t,m.clock.sec+m.clock.nanosec*1e-9))
        elif k=="/drive/telemetry": tel=m.data
        else: O[k].append((t,m.twist.twist.linear.x,m.twist.twist.angular.z,m.pose.pose.position.x,m.pose.pose.position.y))
for k in sorted(n): print(f"{k:62s} {n[k]:6d} maior intervalo {gap[k]:.2f}s")
def integ(a): 
    s=[0,0,0,0]
    for p,q in zip(a,a[1:]):
        dt=min(q[0]-p[0],.2)
        s[0]+=max(p[1],0)*dt; s[1]+=min(p[1],0)*dt; s[2]+=max(p[2],0)*dt; s[3]+=min(p[2],0)*dt
    return "frente %.2f m, re %.2f m, giro+ %.2f rad, giro- %.2f rad"%tuple(s)
if C: print("cmd_vel    ",integ(C),"| v",round(min(c[1] for c in C),2),round(max(c[1] for c in C),2),"w",round(min(c[2] for c in C),2),round(max(c[2] for c in C),2))
for k,a in O.items():
    print(k,integ(a),"| v",round(min(c[1] for c in a),2),round(max(c[1] for c in a),2),"w",round(min(c[2] for c in a),2),round(max(c[2] for c in a),2))
if len(K)>1: print("fator tempo real",round((K[-1][1]-K[0][1])/(K[-1][0]-K[0][0]),3))
if tel: print("telemetria",tel[:500])
