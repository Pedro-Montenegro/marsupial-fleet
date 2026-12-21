# Marsupial Fleet

Software do Marsupial, robô 4WD skid-steer que funciona como base móvel e de
controle de uma frota autônoma: ele transporta um drone e um segundo robô e
coordena os três em missões de reconhecimento, resgate e supervisão.

Plataforma atual: Jetson Orin Nano, ROS 2 Humble, 2× ODrive v3.6 (fw 0.5.1)
comandados pela CAN, RPLIDAR A2 e RealSense D435i (USB 3).

## Pacotes

| Pacote | Função |
|---|---|
| `marsupial_robot_base` | Odometria, ODrive (USB e CAN), gamepad, calibração |
| `marsupial_robot_interfaces` | Mensagens e serviços |
| `marsupial_robot_localization` | EKF e AMCL |
| `marsupial_robot_navigation` | Nav2, mapeamento e missões |
| `marsupial_robot_sensors` | Bringup dos sensores |
| `marsupial_ui_bridge` | Ponte com a interface |
| `marsupial_robot_description` | URDF/xacro do robô, com malhas do CAD (Fusion 360) |
| `marsupial_robot_gazebo` | Gêmeo digital no Gazebo Fortress |
| `sllidar_ros2` | Driver do RPLIDAR A2, o lidar em uso (`/dev/rplidar`, tópico `/scan`) |
| `m1ct_d2` | Driver do lidar antigo, sem uso, mantido para voltar atrás se preciso |
| `vl53l8cx_driver` | Driver do sensor VL53L8CX |

`tools/` tem os testes de giro, os scripts de diagnóstico do ODrive, as regras
de udev e a instalação do Jetson. `tools/gravacao/` tem as ferramentas de
gravação de sessões, mapa 3D da câmera e espelho ao vivo robô → gêmeo (veja o
README de lá). Anotações antigas estão em `Documentacao/`.

## Estado atual (dezembro de 2026)

Testado no robô: base pela CAN, sensores, teleoperação e mapeamento com
slam_toolbox (mapa do laboratório sem saltos).

- **CAN:** IDs conferidos em 2026-12-17: direita RR=0 e FR=1, esquerda FL=2 e
  RL=3. O adaptador USB-CAN vira `can0` (250 kbit/s); se ficar `DOWN`, rode
  `sudo systemctl restart mjv-can.service`. Teste só de leitura:
  `python3 tools/test_can_spin.py --check`.
- **Watchdog dos ODrives desligado:** se a comunicação cair com o robô andando,
  a roda segue na última velocidade. Fique perto da chave geral.
- **Baterias:** uma por lado. Antes de armar, confira o Vbus dos dois ODrives;
  diferença grande entre os lados indica bateria fraca.
- **Testes de desempenho:** `performance_logger` espera `drive/telemetry`, que
  o `odom_node_4wd` por USB não publica (o nó CAN publica).
- **Mapas:** ficam em `~/maps`, fora do repositório. Os launches de localização
  usam `Lab_30032026.yaml` como padrão; se ele não existir, passe outro mapa.
- **ODrive:** depois de `save_configuration()`, chame `reboot()`. A placa nem
  sempre reinicia sozinha.
- **Imagem comprimida da câmera:** no Jetson, `.../color/image_raw/compressed`
  sai vazia (OpenCV 4.5 e 4.8 no mesmo processo). Use
  `tools/gravacao/cor_jpeg.py`, que publica `/cor/image_raw/compressed`.

## Build

```bash
mkdir -p ~/marsupial_fleet_ws
git clone https://github.com/Pedro-Montenegro/marsupial-fleet.git ~/marsupial_fleet_ws/src
cd ~/marsupial_fleet_ws
source /opt/ros/humble/setup.bash
colcon build
```

## Dependências externas

A câmera RealSense D435i não está neste repositório. Ela usa `realsense-ros`
4.58.2 e `librealsense` 2.58.2. No Jetson, a `librealsense` foi compilada do
código-fonte com RSUSB e CUDA, para não precisar modificar o kernel:

```bash
cmake .. -DBUILD_EXAMPLES=OFF -DFORCE_RSUSB_BACKEND=ON -DBUILD_WITH_CUDA=ON
```

Depois, compile o `realsense-ros` no workspace, fora de `src/`. Evite o pacote
`apt` no Jetson: ele pode trazer outra `librealsense`.

```bash
cd ~/marsupial_fleet_ws
git clone --depth 1 --branch 4.58.2 https://github.com/IntelRealSense/realsense-ros.git external/realsense-ros
colcon build --packages-up-to realsense2_camera realsense2_description --cmake-args -DCMAKE_BUILD_TYPE=Release
```

O `setup_nuc.sh` instala a biblioteca por `apt` e vale para o NUC, não para o
Jetson.

## Instalação no Jetson

`tools/setup_jetson.sh` instala as dependências, compila a `librealsense` e
copia as regras de udev. Baixe antes o código da `librealsense` 2.58.2 em
`~/marsupial_fleet_ws/`.

## Regras de udev

```bash
sudo cp tools/udev/*.rules /etc/udev/rules.d/
sudo udevadm control --reload-rules && sudo udevadm trigger
```

## Teleoperação

```bash
source ~/marsupial_fleet_ws/install/setup.bash
ros2 launch marsupial_robot_base bringup_base_4wd_can.launch.py                      # base (arma os motores)
ros2 launch marsupial_robot_base gamepad_teleop_4wd.launch.py include_base:=false    # gamepad
```

Segure **LB** para andar; **RB** é o turbo. Sem `include_base:=false`, o
teleop sobe a base antiga por USB. Gamepad Data Frog em modo Xbox: se não
reconectar com Home, pareie de novo com X+Home.

## Mapeamento

```bash
ros2 launch marsupial_robot_navigation mapping.launch.py
ros2 launch marsupial_robot_base gamepad_teleop_4wd.launch.py include_base:=false
```

O `mapping.launch.py` sobe a base CAN, o lidar, a IMU da D435i, o desconto do
viés do giroscópio (`tools/imu_sem_vies.py`), o EKF e o slam_toolbox.
**Deixe o robô parado nos primeiros ~15 s** (calibração do giroscópio). Ande
devagar, faça curvas lentas e volte ao ponto de partida. Salve o mapa antes de
encerrar:

```bash
ros2 run nav2_map_server map_saver_cli -f ~/maps/NOME --ros-args -p save_map_timeout:=10.0
```

O lidar A2 é montado girado: **yaw −84,2°** em `sensors.launch.py` (medido em
2026-12-21). Se o lidar for mexido, meça de novo com
`tools/gravacao/yaw_por_movimento.py` a partir de um rosbag andando reto. Com o
yaw errado, as paredes do mapa saem duplicadas ou em ângulo.

## Simulação (gêmeo digital)

Gazebo Fortress com `ros_gz`. A simulação publica os mesmos tópicos e frames
do robô real (`/cmd_vel`, `/wheel/odom`, `/scan`, `/camera/camera/imu`), então
EKF, slam_toolbox e Nav2 usam as mesmas configurações. Também publica
`/ground_truth/odom`, a pose real do robô, que só existe na simulação.

```bash
sudo apt install ros-humble-ros-gz ros-humble-xacro ros-humble-joint-state-publisher-gui \
  ros-humble-robot-localization ros-humble-slam-toolbox ros-humble-navigation2 ros-humble-nav2-bringup
colcon build --packages-up-to marsupial_robot_gazebo
source install/setup.bash

ros2 launch marsupial_robot_gazebo sim.launch.py             # só Gazebo + RViz
ros2 launch marsupial_robot_gazebo sim_mapping.launch.py     # + EKF + slam_toolbox
ros2 launch marsupial_robot_gazebo sim_navigation.launch.py  # + Nav2
ros2 launch marsupial_robot_gazebo sim_gamepad.launch.py      # controle remoto pelo teclado
```

`sim_gamepad` abre uma janela que emula o gamepad (publica `/joy`) e roda o mesmo
`gamepad_teleop` do robô real: **Espaço** = LB (homem-morto), **Shift** = RB (turbo),
**WASD/setas** = analógico. A janela precisa estar em foco.

Use `ROS_DOMAIN_ID=77 ROS_LOCALHOST_ONLY=1` para não cruzar com o robô na rede.
Depois do Ctrl+C, confira se sobrou algum `ign gazebo` (`ps aux | grep 'ign gazebo'`):
um servidor órfão quebra o próximo launch.

Opções: `headless:=true` roda sem interface; `enable_camera:=true` liga o RGB-D
da D435i, que é pesado sem GPU.

Para ficar mais perto do tempo real em computador sem GPU, use o mundo com passo
de 2 ms (mesma física): `world:=$PWD/src/tools/gravacao/lab_tempo_real.sdf`.
As caixas do `lab.sdf` (40–50 cm) ficam abaixo do feixe do lidar (58 cm), como
obstáculos baixos no robô real.

A geometria vem do modelo do Fusion 360 (veja `marsupial_robot_description/meshes/README.md`
e `tools/fusion/exportar_visiveis.py`). As posições do lidar e da câmera no xacro seguem o
CAD e diferem poucos centímetros das medidas com trena usadas no robô real
(`sensors.launch.py`); o giro de montagem do lidar não é simulado.
