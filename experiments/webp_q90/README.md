# Protótipos experimentais de animação WebP

Gerados com o script `tools/prototype_webp_compression.py`, usando Pillow WebP quality=90, method=4 e exact=true. Estes arquivos não substituem as animações usadas pelo app e ficam fora de `assets/`.

| Origem | Protótipo | Bytes originais | Bytes protótipo | Quadros | Duração | Alpha | Erro RGB médio | PSNR |
|---|---|---:|---:|---:|---:|---|---:|---:|
| `assets/luna/luna_idle.webp` | `luna_idle_q90.webp` | 242.004 | 146.068 | 16 | 1.920 ms | idêntico | 3,3868 | 26,35 dB |
| `assets/accessories/crown/luna_idle.webp` | `crown_luna_idle_q90.webp` | 254.384 | 230.640 | 16 | 1.920 ms | idêntico | 3,7861 | 24,10 dB |

`comparison.png` mostra os quadros iniciais, originais e comprimidos, lado a lado. A compressão q90 reduz o tamanho desses exemplos mantendo número de quadros, durações, loop e máscara alpha, com erro nas cores RGB. A perda visual deve ser avaliada manualmente antes de propor o formato para produção.

Também foi testada recompressão WebP lossless, exact=true, com os mesmos quadros e duração na amostra de Luna carente. Os pixels e tempos foram preservados, mas o tamanho aumentou de 589.410 para 1.592.674 bytes porque o encoder recompôs os quadros completos. Essa estratégia não deve ser aplicada em lote.
