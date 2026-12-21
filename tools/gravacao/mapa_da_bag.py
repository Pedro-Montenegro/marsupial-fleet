"""Extrai o ultimo /map da bag (pgm + yaml + png com o trajeto) e confere as imagens."""
import sys,math,numpy as np,rosbag2_py
from PIL import Image,ImageDraw
from rclpy.serialization import deserialize_message as DS
from nav_msgs.msg import OccupancyGrid,Odometry
from geometry_msgs.msg import PoseWithCovarianceStamped as PC
from sensor_msgs.msg import CompressedImage as CI
r=rosbag2_py.SequentialReader(); r.open(rosbag2_py.StorageOptions(uri=sys.argv[1],storage_id="sqlite3"),rosbag2_py.ConverterOptions("cdr","cdr"))
m=None;P=[];tam=[];prof=[];saida=sys.argv[2]
while r.has_next():
    k,b,t=r.read_next()
    if k=="/map": m=b
    elif k=="/pose": q=DS(b,PC).pose.pose; P.append((t*1e-9,q.position.x,q.position.y,2*math.atan2(q.orientation.z,q.orientation.w)))
    elif k=="/cor/image_raw/compressed": tam.append(len(DS(b,CI).data))
    elif k.endswith("compressedDepth"): prof.append(len(DS(b,CI).data))
m=DS(m,OccupancyGrid); i=m.info; g=np.array(m.data,np.int8).reshape(i.height,i.width); im=np.full(g.shape,205,np.uint8); im[(g>=0)&(g<=25)]=254; im[g>=65]=0; im=im[::-1]
Image.fromarray(im).save(saida+".pgm"); open(saida+".yaml","w").write(f"image: {saida.split('/')[-1]}.pgm\nmode: trinary\nresolution: {i.resolution:.3f}\norigin: [{i.origin.position.x:.3f}, {i.origin.position.y:.3f}, 0]\nnegate: 0\noccupied_thresh: 0.65\nfree_thresh: 0.25\n")
e=4; I=Image.fromarray(im).convert("RGB").resize((i.width*e,i.height*e),0); d=ImageDraw.Draw(I); f=lambda p:((p[1]-i.origin.position.x)/i.resolution*e,(i.height-(p[2]-i.origin.position.y)/i.resolution)*e)
d.line([f(p) for p in P],fill=(30,120,255),width=3); I.save(saida+".png")
print("mapa %.1f x %.1f m, poses %d, percurso %.1f m"%(i.width*i.resolution,i.height*i.resolution,len(P),sum(math.dist(a[1:3],b[1:3]) for a,b in zip(P,P[1:]))))
s=[(math.dist(a[1:3],b[1:3]),b[0]-a[0],b[0]-P[0][0]) for a,b in zip(P,P[1:])]; print("maiores passos entre poses (m, s, instante):",[tuple(round(v,2) for v in x) for x in sorted(s,reverse=True)[:4]])
print("cor: %d imagens, vazias %d, min %d bytes | profundidade: %d, vazias %d"%(len(tam),tam.count(0),min(tam),len(prof),prof.count(0)))
