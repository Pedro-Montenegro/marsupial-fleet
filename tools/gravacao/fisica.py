# comandos contados no relogio da SIMULACAO, direto no dominio 77
import rclpy, math, time
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rosgraph_msgs.msg import Clock
rclpy.init(); n=rclpy.create_node("fisica"); s={"t":None}
yaw=lambda q: math.atan2(2*(q.w*q.z+q.x*q.y),1-2*(q.y*q.y+q.z*q.z))
def od(k):
    def f(m):
        p=m.pose.pose; y=yaw(p.orientation); a=s.get(k)
        tot=0 if a is None else a[3]+math.remainder(y-a[2],2*math.pi)
        s[k]=(p.position.x,p.position.y,y,tot)
    return f
n.create_subscription(Clock,"/clock",lambda m:s.update(t=m.clock.sec+m.clock.nanosec*1e-9),10)
n.create_subscription(Odometry,"/ground_truth/odom",od("real"),10); n.create_subscription(Odometry,"/wheel/odom",od("rodas"),10)
pub=n.create_publisher(Twist,"/cmd_vel",10)
def espera(dt,v=0.,w=0.):
    t0=s["t"]; u=0
    while s["t"]-t0<dt:
        rclpy.spin_once(n,timeout_sec=.01)
        if time.time()-u>.03: m=Twist(); m.linear.x=v; m.angular.z=w; pub.publish(m); u=time.time()
while s["t"] is None or "real" not in s or "rodas" not in s: rclpy.spin_once(n,timeout_sec=.1)
espera(1)
for nome,v,w,d in (("reta 0,3 m/s",.3,0.,4),("giro 0,8 rad/s",0.,.8,5),("curva 0,2 / 0,4",.2,.4,5)):
    a=dict(s); r=time.time(); espera(d,v,w); espera(1.5); r=time.time()-r
    x=" ".join(f"| {k}: {math.hypot(s[k][0]-a[k][0],s[k][1]-a[k][1]):.2f} m {s[k][3]-a[k][3]:.2f} rad" for k in ("rodas","real"))
    print(f"{nome} por {d}s sim: comandado {v*d:.2f} m {w*d:.2f} rad {x} | tempo real {(d+1.5)/r:.2f}",flush=True)
