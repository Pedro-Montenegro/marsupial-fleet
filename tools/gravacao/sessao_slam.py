"""Sessao de SLAM no chao: base + EKF + slam_toolbox + bag. Para antes do tempo se existir ~/logs_teste_20261221/PARAR.
Liga a base por tempo limitado, grava a bag, vigia tensao/erros e SEMPRE desarma no fim."""
import can, os, signal, struct, subprocess, sys, time
DUR=float(sys.argv[1]); VMIN=30.0
L=os.path.expanduser("~/logs_teste_20261221"); hora=time.strftime("%H%M%S"); PARAR=L+"/PARAR"
if os.path.exists(PARAR): os.remove(PARAR)
W=os.path.expanduser("~/marsupial_fleet_ws/install/")
def diz(*a): print(time.strftime("%T"),*a,flush=True)
bus=can.interface.Bus(channel="can0",interface="socketcan")
v={}; hb={}
def le(seg):
    fim=time.time()+seg
    for nid in (0,2): bus.send(can.Message(arbitration_id=(nid<<5)|0x17,is_remote_frame=True,dlc=8,is_extended_id=False))
    while time.time()<fim:
        m=bus.recv(timeout=0.05)
        if m is None or m.is_remote_frame: continue
        nid,c=m.arbitration_id>>5,m.arbitration_id&0x1f
        if c==0x17 and len(m.data)>=4: v[nid]=struct.unpack("<f",bytes(m.data[:4]))[0]
        if c==0x01 and len(m.data)>=5: hb[nid]=(struct.unpack("<I",bytes(m.data[:4]))[0],m.data[4],time.time())
def idle():
    for _ in range(3):
        for n in range(4):
            bus.send(can.Message(arbitration_id=(n<<5)|0x0D,data=struct.pack("<ff",0,0),is_extended_id=False))
            bus.send(can.Message(arbitration_id=(n<<5)|0x07,data=struct.pack("<I",1),is_extended_id=False))
        time.sleep(0.1)
def sobe(nome,cmd): return subprocess.Popen(cmd,stdin=subprocess.DEVNULL,stdout=open(f"{L}/{nome}_{hora}.log","w"),stderr=subprocess.STDOUT,start_new_session=True)
def para(p,t):
    if p is None or p.poll() is not None: return
    os.killpg(p.pid,signal.SIGINT)
    try: p.wait(t)
    except subprocess.TimeoutExpired: os.killpg(p.pid,signal.SIGKILL)
le(1.5)
diz("antes: Vbus DIR/ESQ",{k:round(x,2) for k,x in v.items()},"eixos (erro,estado)",{k:x[:2] for k,x in hb.items()})
if len(v)<2 or min(v.values())<33 or len(hb)<4 or any(x[0] for x in hb.values()):
    diz("ABORTADO antes de armar"); sys.exit(1)
base=bag=ekf=slam=cov=None; mins={0:99,2:99}; motivo="tempo concluido"
try:
    bag=sobe("bag",["ros2","bag","record","-o",f"{L}/bag_slam_{hora}","/scan","/cmd_vel","/joy","/wheel/odom","/drive/telemetry","/ui/drive_status","/camera/camera/imu","/imu/sem_vies","/cor/image_raw/compressed","/odometry/filtered","/map","/pose","/camera/camera/color/camera_info","/camera/camera/aligned_depth_to_color/image_raw/compressedDepth","/camera/camera/aligned_depth_to_color/camera_info","/tf","/tf_static"])
    time.sleep(3)
    base=sobe("base",["ros2","launch","marsupial_robot_base","bringup_base_4wd_can.launch.py"])
    t0=time.time(); armado=None; ult=0
    while True:
        le(0.4); now=time.time()
        for k in v: mins[k]=min(mins[k],v[k])
        if armado is None and all(hb[n][1]==8 for n in range(4)): armado=now; diz("ARMADO")
        if armado and ekf is None:
            cov=sobe("odom_cov",["python3","-u",L+"/odom_simples.py","--so-cov"])  # rodas com covariancia zero fazem o EKF saltar metros
            ekf=sobe("ekf",["ros2","run","robot_localization","ekf_node","--ros-args","-r","__node:=ekf_odom","--params-file",W+"marsupial_robot_localization/share/marsupial_robot_localization/config/ekf.yaml","-p","imu0:=/imu/sem_vies","-p","odom0:=/wheel/odom_cov","-p","odom0_config:=[false,false,false,false,false,false,true,true,false,false,false,false,false,false,false]"])
            slam=sobe("slam",["ros2","run","slam_toolbox","async_slam_toolbox_node","--ros-args","-r","__node:=slam_toolbox","--params-file",W+"marsupial_robot_navigation/share/marsupial_robot_navigation/config/slam_toolbox_mapping.yaml"])
            diz("SLAM LIGADO")
        if armado is None and now-t0>18: motivo="nao armou em 18 s"; break
        if any(now-hb[n][2]>1.0 for n in range(4)): motivo="CAN sem heartbeat"; break
        if armado and any(hb[n][0] for n in range(4)): motivo=f"erro no eixo {hb}"; break
        if armado and any(hb[n][1]!=8 for n in range(4)): motivo=f"eixo desarmou sozinho {hb}"; break
        if min(v.values())<VMIN: motivo=f"tensao baixa {v}"; break
        if base.poll() is not None: motivo="base encerrou"; break
        if os.path.exists(PARAR): motivo="parada pedida"; break
        if armado and now-armado>DUR: break
        if now-ult>5: ult=now; diz("Vbus DIR %.1f ESQ %.1f"%(v[0],v[2]))
finally:
    try: para(base,5)
    finally: idle()
    le(1.5); diz("FIM:",motivo); diz("Vbus minimo DIR %.2f ESQ %.2f"%(mins[0],mins[2]))
    diz("eixos no fim (erro,estado; 1=desarmado)",{k:x[:2] for k,x in hb.items()})
    if slam and slam.poll() is None:
        try: r=subprocess.run(["ros2","run","nav2_map_server","map_saver_cli","-f",f"{L}/mapa_{hora}"],capture_output=True,text=True,timeout=20); diz("mapa salvo" if os.path.exists(f"{L}/mapa_{hora}.pgm") else "MAPA NAO SALVO "+r.stderr[-200:])
        except subprocess.TimeoutExpired: diz("MAPA NAO SALVO: demorou demais")
    para(ekf,4); para(cov,3); para(slam,5); para(bag,8); diz("ENCERRADO bag_slam_"+hora)
