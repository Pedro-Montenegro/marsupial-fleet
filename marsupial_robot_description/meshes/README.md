# Malhas do Marsupial (do Fusion 360, 2026-12-07)

| Arquivo | Frame (origem) | Origem no CAD |
|---|---|---|
| `chassis.stl` | `chassis_link`: centro da caixa do chassi | todos os corpos visíveis, exceto motores e D435i |
| `wheel_left.stl` / `wheel_right.stl` | `*_wheel_link`: centro do **pneu** | `hoverboard_motor_assembly*` (o pneu fica 21,4 mm para fora do centro do conjunto) |
| `camera.stl` | `camera_link`: centro da D435i | `D435i_Solid` |

Unidades: mm (o xacro usa `scale="0.001 0.001 0.001"`). Eixos já no padrão ROS
(x frente, y esquerda, z cima). As malhas foram simplificadas (agrupamento de vértices
de 1 a 2,5 mm). O lidar é um cilindro: o "Protótipo Lidar" do CAD é de um sensor
antigo, montado na mesma posição.

## Como foram geradas
1. No Fusion, `tools/fusion/exportar_visiveis.py` exporta os STLs (nas coordenadas
   locais de cada componente) e o `manifesto.csv`, com a matriz de cada ocorrência.
2. Aplica-se a matriz a cada corpo (o erro, conferido contra a caixa envolvente, foi
   ≤ 0,07 mm). A conversão Fusion → ROS é x = X, y = −Z, z = Y, com `base_link` no
   chão e no centro das quatro rodas.

Eixos do Fusion nesta montagem: X frente, Y cima, Z direita.
