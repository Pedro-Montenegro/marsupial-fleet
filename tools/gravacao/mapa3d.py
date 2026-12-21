#!/usr/bin/env python3
"""Acumula a nuvem colorida da D435i no frame do mapa (roda no NOTEBOOK).
Voxel de 4 cm, so ate --alcance metros (a profundidade erra mais longe).
Nao corrige o que ja foi acumulado se o SLAM fechar um loop. Ctrl+C salva um .ply."""
import argparse, time, numpy as np, rclpy
from rclpy.duration import Duration
from rclpy.qos import qos_profile_sensor_data as BE, QoSProfile, DurabilityPolicy
from rclpy.time import Time
from sensor_msgs.msg import CameraInfo, Image, PointCloud2, PointField
from tf2_ros import Buffer, TransformListener
a=argparse.ArgumentParser(); a.add_argument("--frame",default="map"); a.add_argument("--alcance",type=float,default=2.5); a.add_argument("--saida",default=""); a=a.parse_args()
V=.04; rclpy.init(); n=rclpy.create_node("mapa3d"); b=Buffer(cache_time=Duration(seconds=20)); TransformListener(b,n)
g={"k":None,"cor":[],"prof":[]}; M={}; cont=[0,0]
n.create_subscription(CameraInfo,"/viz/depth/camera_info",lambda m:g.update(k=m.k),BE)
def guarda(c):
    def f(m): g[c].append(m); del g[c][:-30]
    return f
n.create_subscription(Image,"/viz/color/image_raw",guarda("cor"),BE); n.create_subscription(Image,"/viz/depth/image_raw",guarda("prof"),BE)
pub=n.create_publisher(PointCloud2,"/viz/mapa3d",QoSProfile(depth=1,durability=DurabilityPolicy.TRANSIENT_LOCAL))
seg=lambda m:m.header.stamp.sec+m.header.stamp.nanosec*1e-9
def soma():
    if not g["k"] is not None or not g["cor"]: return
    for p in reversed(g["prof"]):
        c=min(g["cor"],key=lambda c:abs(seg(c)-seg(p)))
        if abs(seg(c)-seg(p))>.04 or not b.can_transform(a.frame,p.header.frame_id,Time.from_msg(p.header.stamp)): continue
        t=b.lookup_transform(a.frame,p.header.frame_id,Time.from_msg(p.header.stamp)).transform; break
    else: cont[1]+=1; return
    q=t.rotation; x,y,z,w=q.x,q.y,q.z,q.w
    R=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
    d=np.frombuffer(bytes(p.data),np.uint16).reshape(p.height,p.width)[::4,::4]/1000.; r=np.frombuffer(bytes(c.data),np.uint8).reshape(c.height,c.step)[:,:c.width*3].reshape(c.height,c.width,3)[::4,::4]
    if c.encoding=="bgr8": r=r[...,::-1]
    v,u=np.mgrid[:p.height:4,:p.width:4]; ok=(d>.3)&(d<a.alcance); k=g["k"]; d=d[ok]
    P=np.c_[(u[ok]-k[2])*d/k[0],(v[ok]-k[5])*d/k[4],d]@R.T+[t.translation.x,t.translation.y,t.translation.z]
    I,j=np.unique(np.floor(P/V).astype(int),axis=0,return_index=True)
    for i,cor in zip(map(tuple,I.tolist()),r[ok][j].tolist()): M[i]=cor
    g["prof"].clear(); cont[0]+=1
def matriz():
    P=(np.array(list(M.keys()))+.5)*V; C=np.array(list(M.values()),np.uint32); return P.astype(np.float32),C
def publica():
    if not M: return
    P,C=matriz(); D=np.zeros(len(P),[("x","f4"),("y","f4"),("z","f4"),("rgb","u4")]); D["x"],D["y"],D["z"]=P.T; D["rgb"]=C[:,0]<<16|C[:,1]<<8|C[:,2]
    m=PointCloud2(); m.header.frame_id=a.frame; m.header.stamp=n.get_clock().now().to_msg(); m.height=1; m.width=len(D); m.point_step=16; m.row_step=16*len(D); m.is_dense=True
    m.fields=[PointField(name=f,offset=4*i,datatype=PointField.FLOAT32,count=1) for i,f in enumerate(("x","y","z","rgb"))]; m.data=D.tobytes(); pub.publish(m)
n.create_timer(.5,soma); n.create_timer(2.,publica); n.create_timer(5.,lambda:print(f"quadros somados {cont[0]}, sem posicao {cont[1]}, voxels {len(M)}",flush=True))
try: rclpy.spin(n)
except (KeyboardInterrupt,rclpy.executors.ExternalShutdownException): pass
if a.saida and M:
    P,C=matriz(); open(a.saida,"w").write(f"ply\nformat ascii 1.0\nelement vertex {len(P)}\nproperty float x\nproperty float y\nproperty float z\nproperty uchar red\nproperty uchar green\nproperty uchar blue\nend_header\n"+"".join("%.3f %.3f %.3f %d %d %d\n"%(*p,*c) for p,c in zip(P,C))); print("salvo",a.saida)
