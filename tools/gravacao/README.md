# Gravação, mapeamento com câmera e gêmeo ao vivo (2026-12-21)

Ferramentas usadas para gerar material para o artigo. Rodam fora dos pacotes ROS.

| Arquivo | Onde roda | Para quê |
|---|---|---|
| `sensores_up.sh` | robô | Sobe câmera (cor + profundidade + IMU), lidar com yaw corrigido, gamepad, `cor_jpeg.py` e `imu_sem_vies.py` |
| `sessao_slam.py` | robô | Arma a base, liga EKF + slam_toolbox e grava a bag; desarma por tempo, Vbus < 30 V, erro de eixo, falta de heartbeat ou arquivo `PARAR` |
| `teste_guardado.py` | robô | Mesmo esquema, só base + bag (teste com rodas no ar) |
| `cor_jpeg.py` | robô | JPEG da cor em `/cor/image_raw/compressed` (o image_transport do robô publica imagens vazias: OpenCV 4.5 e 4.8 no mesmo processo) |
| `odom_simples.py` | robô | `--so-cov`: republica `/wheel/odom` com covariância (já corrigido no `odom_node_4wd_can`) |
| `repassa_info.py`, `mapa3d.py` | notebook | Descomprime a câmera localmente e acumula um mapa 3D colorido no frame `map` (salva `.ply`) |
| `espelho_cmd_vel.py` | notebook | Espelha `/cmd_vel` do robô (domínio 111) no Gazebo (domínio 77), em mão única |
| `lab_tempo_real.sdf` | notebook | Mundo com passo de 2 ms: mesma física do de 1 ms, mais perto do tempo real (4 ms estraga a física) |
| `fisica.py` | notebook | Reta, giro e curva no relógio da simulação: comandado × rodas × pose real |
| `mapa_da_bag.py`, `saltos.py`, `resumo_bag.py` | qualquer | Extrai o último `/map` da bag com o trajeto, mede saltos do EKF/SLAM, resume tópicos |
| `yaw_por_movimento.py` | qualquer | Yaw do lidar pela direção do deslocamento em trechos retos (refazer sempre que o lidar for mexido) |
| `rviz/*.rviz` | notebook | Câmera (cor, profundidade, nuvem) e mapeamento (mapa, mapa 3D, trajeto, contorno) |
