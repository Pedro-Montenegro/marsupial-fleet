import sys,math,numpy as np,rosbag2_py
from rclpy.serialization import deserialize_message as DS
from nav_msgs.msg import Odometry
from geometry_msgs.msg import PoseWithCovarianceStamped as PC
r=rosbag2_py.SequentialReader(); r.open(rosbag2_py.StorageOptions(uri=sys.argv[1],storage_id="sqlite3"),rosbag2_py.ConverterOptions("cdr","cdr")); E=[];P=[];W=None
while r.has_next():
    k,b,t=r.read_next()
    if k=="/odometry/filtered": m=DS(b,Odometry); E.append((m.header.stamp.sec+m.header.stamp.nanosec*1e-9,m.pose.pose.position.x,m.pose.pose.position.y,m.twist.twist.linear.x,m.twist.twist.linear.y))
    elif k=="/pose": m=DS(b,PC); P.append((m.header.stamp.sec+m.header.stamp.nanosec*1e-9,m.pose.pose.position.x,m.pose.pose.position.y))
    elif k=="/wheel/odom" and W is None: W=DS(b,Odometry); c=W.twist.covariance; print("covariancia rodas vx %g vy %g wz %g"%(c[0],c[7],c[35]))
E,P=np.array(E),np.array(P); d=np.hypot(*np.diff(E[:,1:3],axis=0).T); q=np.hypot(*np.diff(P[:,1:3],axis=0).T)
print("EKF: maior passo %.3f m, passos >10 cm: %d, |vy| max %.2f m/s, percurso %.1f m"%(d.max(),(d>.1).sum(),abs(E[:,4]).max(),d.sum()))
for i in np.argsort(-d)[:4]: print("   t=%.1f passo %.2f m dt %.3f vx %.2f vy %.2f"%(E[i,0]-E[0,0],d[i],E[i+1,0]-E[i,0],E[i+1,3],E[i+1,4]))
print("SLAM: %d poses, maior passo %.2f m, passos >50 cm: %d"%(len(P),q.max(),(q>.5).sum()))
