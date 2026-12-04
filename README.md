
<div align="center">

<img src="assets/brand/lunary_horizontal.png" width="340" alt="Lunary">

# 🌙 Lunary

### Transforme tempo em progresso.

Seu pequeno universo de estudos.

![Python](https://img.shields.io/badge/Python-756587?style=for-the-badge&logo=python&logoColor=white)
![Flet](https://img.shields.io/badge/Flet-A994BB?style=for-the-badge&logo=flutter&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-91AD8A?style=for-the-badge&logo=sqlite&logoColor=white)

![Status](https://img.shields.io/badge/Status-Em%20desenvolvimento-E8A7A2?style=flat-square)
![Android](https://img.shields.io/badge/Android-Planejado-756587?style=flat-square)
![Offline](https://img.shields.io/badge/Offline%20First-D9E4D5?style=flat-square&labelColor=756587)

[Sobre](#-sobre-o-projeto) •
[Funcionalidades](#-funcionalidades) •
[Tecnologias](#-tecnologias) •
[Instalação](#-como-executar) •
[Roadmap](#-roadmap)

</div>

---

## 🌙 Sobre o projeto

O **Lunary** é um aplicativo de organização e produtividade
voltado para estudantes que desejam construir hábitos de
estudo mais consistentes e acompanhar sua evolução de
maneira leve, acolhedora e visual.

O projeto nasceu da ideia de transformar a rotina de
estudos em uma experiência mais agradável, combinando
gerenciamento de tempo, personalização, gamificação
e uma identidade visual inspirada na estética cozy.

Mais do que contabilizar horas, o Lunary busca valorizar
cada pequeno progresso ao longo da jornada de aprendizado.

O aplicativo está sendo desenvolvido com foco em uma
experiência intuitiva, funcionamento offline e futura
disponibilização para dispositivos Android.

---

## 🐾 Conheça a Luna

<div align="center">

<img src="assets/luna/luna_idle.webp" width="200" alt="Luna, mascote do Lunary">

**Uma pequena companheira para grandes jornadas.**

</div>

Luna é a mascote oficial do Lunary, inspirada em uma
cachorrinha real.

Ela acompanha o estudante durante sua rotina, reage
a diferentes momentos do cronômetro e celebra suas
conquistas.

Conforme o usuário avança em sua jornada, novos acessórios
podem ser desbloqueados para personalizar sua companheira.

A proposta é tornar o estudo uma experiência menos
mecânica e mais acolhedora, respeitando o ritmo individual
de cada estudante.

---

## ✨ Funcionalidades

### ⏱️ Foco e produtividade

- Cronômetro livre.
- Temporizador Pomodoro.
- Ciclos de estudo personalizáveis.
- Descansos curtos e longos.
- Pausar, continuar e encerrar sessões.
- Seleção de matérias antes de estudar.
- Preferências de avisos e notificações.
- Cenário de foco que acompanha o horário do dia.

### 📊 Estatísticas e progresso

- Tempo total de estudo.
- Estatísticas diárias, semanais, mensais e anuais.
- Gráficos interativos.
- Distribuição do tempo por matéria.
- Média de duração das sessões.
- Sequência de dias estudados.
- Acompanhamento de metas diárias.

### 📖 Organização dos estudos

- Cadastro e edição de matérias.
- Personalização de cores.
- Arquivamento de matérias.
- Histórico de sessões agrupado por data.
- Filtros por matéria e período.
- Registro manual de estudos.
- Edição e exclusão de registros.

### 🌟 Gamificação

- Sistema de evolução baseado nas fases da Lua.
- Níveis desbloqueados conforme o progresso.
- Medalhas e conquistas.
- Guarda-roupa da Luna.
- Acessórios desbloqueáveis.
- Mascote animada e interativa.

### ⚙️ Personalização e dados

- Perfil personalizado.
- Metas diárias configuráveis.
- Preferências persistentes.
- Armazenamento local com SQLite.
- Exportação e restauração de backups.
- Funcionamento offline, sem necessidade de conta.

---

## 🎨 Identidade visual

A identidade do Lunary foi desenvolvida para transmitir
tranquilidade, aconchego e motivação.

Sua estética combina elementos lunares, tons pastel,
tipografia arredondada e ilustrações delicadas.

| Cor | Hexadecimal | Aplicação |
| --- | --- | --- |
| Lilás | `#756587` | Identidade principal |
| Lavanda | `#DDD7E7` | Superfícies e cartões |
| Creme | `#F7F4EE` | Fundo do aplicativo |
| Rosa suave | `#E8A7A2` | Detalhes e sequência |
| Verde-sálvia | `#D9E4D5` | Progresso e descanso |
| Dourado lunar | `#F4D38E` | Metas e conquistas |
| Carvão | `#2B2B2E` | Contraste e mascote |

### Tipografia

- **Fredoka:** títulos, números e elementos de destaque.
- **Nunito:** textos, descrições e informações.

### Conceito

Cozy · Lunar · Minimalista · Acolhedor

---

## 🛠️ Tecnologias

| Tecnologia | Finalidade |
| --- | --- |
| Python | Linguagem principal |
| Flet | Desenvolvimento da interface |
| SQLite | Banco de dados local |
| Asyncio | Tarefas assíncronas e animações |
| SVG | Ilustrações e gráficos personalizados |
| WebP | Animações da mascote |
| Git | Controle de versão |
| GitHub | Hospedagem do projeto |

---

## 📁 Estrutura do projeto

```text
Lunary/
├── assets/
│   ├── brand/
│   ├── fonts/
│   ├── icons/
│   ├── images/
│   └── luna/
│
├── components/
│   ├── animated_luna.py
│   ├── luna.py
│   └── navbar.py
│
├── screens/
│   ├── home.py
│   ├── focus.py
│   ├── statistics.py
│   ├── history.py
│   ├── profile.py
│   ├── subjects.py
│   ├── achievements.py
│   ├── wardrobe.py
│   ├── preferences.py
│   ├── backup.py
│   ├── onboarding.py
│   └── splash.py
│
├── services/
│   ├── database.py
│   ├── timer.py
│   ├── pomodoro.py
│   ├── statistics.py
│   ├── history.py
│   ├── subjects.py
│   ├── settings.py
│   ├── achievements.py
│   ├── wardrobe.py
│   ├── preferences.py
│   ├── alerts.py
│   └── backup.py
│
├── styles/
│   ├── colors.py
│   ├── theme.py
│   └── typography.py
│
├── main.py
├── requirements.txt
├── .gitignore
└── README.md
```

---

## 🚀 Como executar

### Pré-requisitos

- Python instalado.
- Git instalado.
- Uma versão do Python compatível com as dependências
  do projeto.

### 1. Clone o repositório

```bash
git clone https://github.com/manuflorenca/Lunary.git
cd Lunary
```

### 2. Crie um ambiente virtual

```powershell
python -m venv .venv
```

### 3. Ative o ambiente virtual

No Windows, utilizando PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

No Linux ou macOS:

```bash
source .venv/bin/activate
```

### 4. Instale as dependências

```bash
python -m pip install -r requirements.txt
```

### 5. Execute o aplicativo

```bash
flet run main.py
```

O banco de dados local será inicializado automaticamente
na primeira execução.

O ambiente principal de desenvolvimento e testes do
projeto é o Windows.

---

## 🔒 Privacidade e armazenamento

O Lunary adota uma abordagem offline-first.

Os registros de estudo, configurações, conquistas e
personalizações são armazenados localmente no dispositivo,
utilizando SQLite.

Na versão atual:

- Não é necessário criar uma conta.
- Não é necessário contratar um servidor.
- Não há sincronização com a nuvem.
- Os dados podem ser exportados por meio de backups locais.

---

## 🗺️ Roadmap

### Fundação do aplicativo

- [x] Estrutura inicial do projeto.
- [x] Banco de dados SQLite.
- [x] Navegação entre telas.
- [x] Cronômetro livre.
- [x] Sistema Pomodoro.
- [x] Gerenciamento de matérias.
- [x] Histórico de estudos.
- [x] Estatísticas e gráficos.
- [x] Perfil e metas.
- [x] Sistema de conquistas.
- [x] Guarda-roupa da Luna.
- [x] Backup e restauração local.

### Identidade visual e experiência

- [x] Desenvolvimento da identidade visual.
- [x] Logo personalizada.
- [x] Tela de abertura animada.
- [x] Redesign da Home.
- [x] Luna frontal animada.
- [x] Redesign da tela de Dados.
- [x] Redesign do Histórico.
- [x] Redesign do Perfil e das metas.
- [ ] Refinamentos da tela de Foco.
- [ ] Redesign das telas secundárias.
- [ ] Barra de navegação personalizada.
- [ ] Cenário dinâmico na Home.
- [ ] Novas animações e acessórios da Luna.
- [ ] Revisão de acessibilidade e responsividade.

### Primeira versão pública

- [ ] Revisão geral do código.
- [ ] Testes de estabilidade.
- [ ] Otimização de desempenho.
- [ ] Compilação para Android.
- [ ] Testes em dispositivos reais.
- [ ] Política de privacidade.
- [ ] Preparação da página na Google Play.
- [ ] Lançamento oficial.

### Possibilidades futuras

- [ ] Sincronização opcional na nuvem.
- [ ] Sistema de amizades.
- [ ] Desafios de estudo.
- [ ] Novas formas de personalização.

O planejamento poderá mudar conforme a evolução
do projeto e os resultados dos testes.

---

## 📌 Status do projeto

O Lunary está em desenvolvimento ativo.

Atualmente, suas principais funcionalidades estão
implementadas, e o projeto passa por uma etapa de
refinamento visual, melhorias de experiência e preparação
para futuros testes em dispositivos Android.

Ainda não existe uma versão pública disponível para
download na Google Play.

---

## 👩‍💻 Desenvolvimento

Desenvolvido por
[Manu Florença](https://github.com/manuflorenca).

Este projeto representa uma jornada de aprendizado
em desenvolvimento de software, design de interfaces,
bancos de dados e criação de aplicativos.

---

<div align="center">

<img src="assets/icon.png" width="85" alt="Ícone do Lunary">

### Todo pequeno passo ilumina o caminho.

**Lunary — Transforme tempo em progresso.**

Desenvolvido com dedicação, criatividade e muitas
estrelinhas. 🌙

</div>
