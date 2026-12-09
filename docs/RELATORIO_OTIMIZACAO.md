# Relatório de auditoria e otimização

## Escopo desta etapa

Auditoria inicial do checkout em `otimizacao-pre-beta`, no commit `33e5ffe5418f67d683ca8483b3c52475e4b6d027`. A branch estava limpa antes do trabalho. As branches `main` e `backup-0.1.20-pre-codex` não foram alteradas. Não havia APK nem AAB no repositório.

Esta etapa registra medições reproduzíveis e validações locais. Não foram removidos recursos ou dependências, nem alterados os fluxos do aplicativo, porque a inspeção inicial não comprovou um recurso órfão nem demonstrou uma alteração segura que preserve renderização, compatibilidade Android e Windows. O maior candidato a investigação é a família de imagens da Luna com acessórios, que exige teste visual e análise de como os caminhos são resolvidos antes de qualquer consolidação.

## Diagnóstico inicial

- `pyproject.toml` declara quatro dependências diretas: Flet, Flet Audio, Flet Notifications e Pillow. As três extensões Flet estão fixadas na mesma versão do Flet.
- `requirements.txt` contém 56 linhas de dependências fixadas, aparentemente incluindo ferramentas de desenvolvimento e dependências transitivas. O fluxo de compilação deve ser confirmado antes de alterar esse arquivo, pois a configuração de empacotamento está em `pyproject.toml`.
- `assets` ocupa 37.183.067 bytes (aproximadamente 35,5 MiB) em 115 arquivos. A pasta `assets/accessories` ocupa 21.964.058 bytes, `assets/sounds` 7.347.546 bytes e `assets/luna` 4.428.564 bytes. Há também 25 medalhas/conquistas, 7 arquivos de marca e 2 arquivos de fonte/licença.
- Não foram encontrados arquivos de assets idênticos por SHA-256. A repetição entre acessórios é estrutural, com arquivos correspondentes a vários estados da mascote, e não duplicação binária simples.
- Os cinco WAV são mono, 22.050 Hz, 16 bits. Durações: `luna.wav` 23,7 s, dois alarmes 60 s, `night.wav` 11 s e `rain.wav` 11,9 s. Conversão de formato exige validação no Flet Audio em Android e Windows e comparação auditiva dos loops.
- `target_sdk_version` está em 36, `min_sdk_version` em 24 e a permissão de alarme exato está declarada. O identificador da organização e a versão permanecem conforme o projeto.
- O histórico registra melhorias anteriores em timer, paginação de histórico e consultas SQLite. As medições de bateria, memória e inicialização em dispositivos reais continuam pendentes.

## Arquivos alterados

- `docs/RELATORIO_OTIMIZACAO.md`: registro desta auditoria e do estado das validações.
- `CHANGELOG.md`: entrada desta etapa de auditoria.

## Recursos, dependências e arquitetura

Nenhum asset, dependência ou componente foi removido ou convertido nesta etapa. A auditoria encontrou potenciais ganhos que precisam de validação funcional antes da implementação:

1. Medir cada imagem e animação por estado e acessório, e verificar referências construídas em tempo de execução. Avaliar um formato compartilhado para sobreposição somente com comparação visual de posicionamento, transparência e fluidez.
2. Avaliar compressão de áudio com um protótipo temporário e teste de reprodução/loop nas duas plataformas. Nenhuma substituição por áudio sintetizado foi feita.
3. Confirmar quais grupos de `requirements.txt` são usados por empacotamento e desenvolvimento antes de separá-los. As versões não foram atualizadas.
4. Produzir builds release reproduzíveis e inspecionar APK universal, APKs por ABI e AAB para identificar o peso do runtime, Flutter, bibliotecas nativas e assets empacotados.

## Métricas e testes

| Métrica | Antes | Depois | Redução |
|---|---:|---:|---:|
| APK universal | Não disponível | Não gerado | Não medida |
| APK por arquitetura | Não disponível | Não gerado | Não medida |
| AAB | Não disponível | Não gerado | Não medida |
| Assets do repositório | 37.183.067 bytes | 37.183.067 bytes | 0 |
| Imagens/animações | Categoria ainda não separada por formato | Sem alteração | Não medida |
| Áudios | 7.347.546 bytes | 7.347.546 bytes | 0 |
| Fontes e licença | 163.572 bytes | 163.572 bytes | 0 |
| Dependências diretas no projeto | 4 | 4 | 0 |
| Linhas fixadas em requirements.txt | 56 | 56 | 0 |
| Inicialização, RAM e bateria | Não medida em dispositivo | Não medida | Não medida |
| Consultas SQLite | Sem benchmark de referência | Sem alteração | Não medida |

`python -m compileall -q main.py services screens components styles tests` concluiu com sucesso. `python -m unittest discover -s tests -v` aprovou 107 testes usando `FLET_APP_STORAGE_DATA=/tmp/lunary-optimization-tests`, que mantém os dados de teste em diretório temporário. Sem essa variável, seis módulos não importaram porque tentaram criar `/home/agent/.lunary`, caminho somente leitura neste ambiente. A suíte não precisou alterar dados pessoais.

Não foram realizados testes em Android ou Windows, teste perceptual de áudio/imagens, benchmark de memória/bateria/inicialização, nem build release. Portanto, não há redução de tamanho ou ganho de desempenho medido nesta etapa.

## Riscos e limitações

- Os arquivos de animação com acessórios ocupam a maior parcela do conjunto de assets. Sobreposição em tempo de execução pode reduzir armazenamento, mas pode introduzir diferenças de alinhamento e custo de composição. Precisa de validação visual e de desempenho em dispositivo.
- A compactação de WAV para codec com perdas pode afetar alarmes e transições de loop. A plataforma deve ser validada antes de trocar o formato.
- O ambiente não contém artefatos release para análise e não confirmou configuração Android/Flutter de produção. Tamanho de distribuição e compatibilidade de bibliotecas nativas com páginas de 16 KB não foram verificados.
- Os testes são automatizados e locais. Não representam validação da experiência em aparelhos reais.

## Próximas verificações

- Confirmar o comando de build e os artefatos que o processo Flet produz nesta versão.
- Mapear por referência estática e dinâmica o uso de assets, funções e imports antes de qualquer remoção.
- Gerar builds Android release por ABI e AAB em toolchain compatível, medir cada componente e verificar alinhamento de páginas de 16 KB das bibliotecas nativas.
- Fazer testes visuais e auditivos em Android e Windows antes de otimizar mídia.
- Medir inicialização, memória, consultas SQLite e consumo em aparelhos representativos com dados fictícios.
- Reexecutar a suíte com o diretório temporário `FLET_APP_STORAGE_DATA` configurado.

## Instruções de build

O checkout não forneceu artefatos de referência nem confirmou um comando release reproduzível para a toolchain instalada. Antes de documentar um comando final de APK/AAB, confira a CLI Flet 1.1.4 e o ambiente Flutter/Android usado pela equipe. Gere APK release universal, APKs por ABI e AAB com a configuração oficial do projeto, sem editar arquivos gerados após a compilação. Registre os comandos, versões da toolchain e SHA-256 dos artefatos junto às métricas.
