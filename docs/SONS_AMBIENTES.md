# Sons ambientes — Lunary

Fontes selecionadas (CC0 1.0):

- `rain.wav`: Raining_Steady/Heavy, por Manim8. https://freesound.org/people/Manim8/sounds/469050/
  SHA-256 do WAV de entrada: e4b7b61daf172108084cceab84082fe5d0b332452cd28ba7cb6baa5c4329328f
- `night.wav`: Crickets at night in a forest, por LukaCafuka. https://freesound.org/people/LukaCafuka/sounds/750874/
  SHA-256 do WAV de entrada: f68b9a2e431333486137a6c2527c768f7112a17c7fc46bef5d7ab378d82884ae
- `luna.wav`: Distant Dog Barking 1_2, por Joao_Janz. https://freesound.org/people/Joao_Janz/sounds/483697/
  SHA-256 do WAV de entrada: fa704fa885a99c8817842cb1f599835b63c4bfd5f5951384d6457d21e21ea197

Licença: https://creativecommons.org/publicdomain/zero/1.0/
Adaptações: mono PCM 16 bits/22,05 kHz, ajuste de ganho e transição de loop; latido separado por silêncio.
A procedência dos arquivos de entrada depende do download correto pelo usuário. Os hashes registram os arquivos usados, não certificam a autoria.

## Revisão Android · teste-estabilidade

A chuva anterior tinha 11,904 s. A análise PCM mono a 22.050 Hz não encontrou silêncio nas extremidades. O mixer já mantinha um player com repetição nativa. Para diminuir reinícios do decodificador, a faixa nova incorpora dez voltas com sobreposição de 500 ms e curvas seno/cosseno de potência constante. A fronteira do arquivo foi deslocada para uma região de baixa amplitude. Codificação Vorbis q3.5, ajuste de −0,55 dB. Duração 114,042 s e 609.949 bytes. RMS global antes e depois de −31,13 e −31,17 dBFS. A menor janela de 100 ms ficou em −34,77 dBFS. A diferença absoluta entre primeira e última amostra caiu de 0,00867 para 0,00384. Nenhum desses números garante reprodução sem intervalo em todos os aparelhos. A fonte e o crédito CC0 permanecem os mesmos. Não houve alteração em night.ogg e luna.ogg.

Os recursos Android lunary_focus.ogg e lunary_break.ogg contêm o primeiro toque dos alarmes locais originais, com cerca de 2,5 s cada, recortados na parte silenciosa por cópia do fluxo Vorbis. O sistema usa o volume de notificações, sujeito às preferências do canal. Não são players adicionais do mixer.
