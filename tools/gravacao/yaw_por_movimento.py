"""Yaw do lidar pelo movimento: ICP ponto-linha entre scans em trechos retos (sem usar camera nem odometria lateral).
Frente: a direcao do deslocamento no frame do laser e -yaw. Re: +180."""
import sys,math,numpy as np,rosbag2_py
class cKDTree:   # vizinho mais proximo por forca bruta (o scipy do notebook nao funciona com NumPy 2)
    def __init__(self,A): self.A=A.astype(np.float32); self.n=(self.A**2).sum(1)
    def query(self,P,k=1):
        P=P.astype(np.float32); d=np.maximum((P**2).sum(1)[:,None]+self.n-2*P@self.A.T,0)
        if k==1: j=d.argmin(1); return np.sqrt(d[np.arange(len(P)),j]),j
        return None,np.argpartition(d,k,axis=1)[:,:k]
from rclpy.serialization import deserialize_message as DS
from sensor_msgs.msg import LaserScan,Imu
from nav_msgs.msg import Odometry
r=rosbag2_py.SequentialReader(); r.open(rosbag2_py.StorageOptions(uri=sys.argv[1],storage_id="sqlite3"),rosbag2_py.ConverterOptions("cdr","cdr"))
r.set_filter(rosbag2_py.StorageFilter(topics=["/scan","/imu/sem_vies","/wheel/odom"])); st=lambda h:h.stamp.sec+h.stamp.nanosec*1e-9; L=[];G=[];V=[]
while r.has_next():
    k,b,_=r.read_next()
    if k=="/scan": L.append(DS(b,LaserScan))
    elif k=="/wheel/odom": m=DS(b,Odometry); V.append((st(m.header),m.twist.twist.linear.x))
    else: m=DS(b,Imu); G.append((st(m.header),-m.angular_velocity.y))
G,V=np.array(G),np.array(V); ig=np.r_[0,np.cumsum(G[1:,1]*np.clip(np.diff(G[:,0]),0,.1))]; iv=np.r_[0,np.cumsum(V[1:,1]*np.clip(np.diff(V[:,0]),0,.2))]
def pts(m): a=np.array(m.ranges); t=m.angle_min+m.angle_increment*np.arange(len(a)); o=np.isfinite(a)&(a>.6)&(a<8); return np.c_[a[o]*np.cos(t[o]),a[o]*np.sin(t[o])][::3]
def icp(A,B,g):
    T=cKDTree(A); _,i=T.query(A,8); X=A[i]-A[i].mean(1,keepdims=True); w,v=np.linalg.eigh(np.einsum("nki,nkj->nij",X,X)); N=v[:,:,0]; bom=w[:,0]<.02*w[:,1]; th,t=g,np.zeros(2)
    for it in range(40):
        c,s=math.cos(th),math.sin(th); P=B@np.array([[c,s],[-s,c]])+t; d,j=T.query(P); o=(d<(.4 if it<15 else .1))&bom[j]; n=N[j[o]]; e=((A[j[o]]-P[o])*n).sum(1); q=P[o]-t
        J=np.c_[n,n[:,1]*q[:,0]-n[:,0]*q[:,1]]; x=np.linalg.lstsq(J,e,rcond=None)[0]; t=t+x[:2]; th+=x[2]
        if np.abs(x).max()<1e-5: break
    return th,t,np.sqrt((e**2).mean()),np.linalg.svd(J[:,:2],compute_uv=False).min()/math.sqrt(len(e)),o.mean()
R=[]; i=0
while i<len(L)-1:
    a=st(L[i].header); j=i+1
    while j<len(L) and abs(np.interp(st(L[j].header),V[:,0],iv)-np.interp(a,V[:,0],iv))<.35 and st(L[j].header)-a<3: j+=1
    if j>=len(L): break
    b=st(L[j].header); ds=np.interp(b,V[:,0],iv)-np.interp(a,V[:,0],iv); h=np.interp(np.linspace(a,b,30),G[:,0],ig); 
    if abs(ds)>=.35 and np.ptp(h)<math.radians(2.5):
        th,t,e,ob,fr=icp(pts(L[i]),pts(L[j]),h[-1]-h[0]); d=np.hypot(*t)
        if d>.15 and e<.03 and ob>.25 and fr>.5:
            gm=np.mean(h)-h[0]   # direcao media do corpo durante o trecho
            lx=np.array([.31,0]) # braco do laser: desprezivel com giro <2,5 graus, corrigido abaixo
            y=-(math.atan2(t[1],t[0])+(math.pi if ds<0 else 0))+gm; dy=.31*(h[-1]-h[0]); y+=math.atan2(dy,abs(d))*(1 if ds>0 else -1)
            R.append((math.degrees(math.remainder(y,2*math.pi)),ds>0,d,abs(ds),e)); i=j; continue
    i+=2
A=np.array(R,float); print("trechos retos",len(A))
for n,s in (("frente",A[A[:,1]==1]),("re",A[A[:,1]==0]),("todos",A)):
    if len(s): m=np.median(s[:,0]); print("%s: n %d yaw mediano %.1f, dispersao (MAD) %.1f graus, laser/rodas %.2f"%(n,len(s),m,np.median(abs(s[:,0]-m)),np.median(s[:,2]/s[:,3])))
print(np.round(np.sort(A[:,0]),1))
