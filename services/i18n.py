"""Lunary's offline UI translations. Database identifiers stay in Portuguese."""
from pathlib import Path
from tempfile import NamedTemporaryFile
import os
import re
from services.database import DATA_DIR

LANGUAGE_FILE = Path(DATA_DIR) / 'language.txt'
LANGUAGES = {'pt-BR': 'Português (Brasil)', 'en': 'English'}
MAX_LANGUAGE_BYTES = 64 * 1024


def saved_language():
    import stat
    try:
        st = os.lstat(LANGUAGE_FILE)
        if stat.S_ISLNK(st.st_mode) or not stat.S_ISREG(st.st_mode) or st.st_size > MAX_LANGUAGE_BYTES:
            return 'pt-BR'
        with LANGUAGE_FILE.open('rb') as handle:
            raw = handle.read(MAX_LANGUAGE_BYTES + 1)
        if len(raw) > MAX_LANGUAGE_BYTES:
            return 'pt-BR'
        code = raw.decode('utf-8').strip()
        return code if code in LANGUAGES else 'pt-BR'
    except (OSError, UnicodeError):
        return 'pt-BR'


# Idioma ativo, atualizado sem reiniciar o aplicativo.
LANGUAGE = saved_language()
CATALOG = {'Início': 'Home', 'Foco': 'Focus', 'Dados': 'Stats', 'Histórico': 'History', 'Perfil': 'Profile', 'Configurações': 'Settings', 'Minha Luna': 'My Luna', 'Minha jornada lunar': 'My lunar journey', 'Acompanhe seus níveis e conquistas': 'Track your levels and achievements', 'Personalize sua companheira': 'Customize your companion', 'Personalize sua experiência': 'Customize your experience', 'Meus dados': 'My data', 'Exporte ou restaure seu progresso': 'Export or restore your progress', 'Não foi possível salvar a aparência. Tente novamente.': 'Could not save appearance. Try again.', 'Ativar modo claro': 'Switch to light mode', 'Ativar modo escuro': 'Switch to dark mode', 'Mais um dia para brilhar.': 'Another day to shine.', 'Toque na Luna para interagir': 'Tap Luna to interact', 'Estudado hoje': 'Studied today', 'Seu tempo floresce': 'Your time blossoms', 'Minha sequência': 'My streak', 'Cultivando hábitos': 'Building habits', 'Começar a estudar': 'Start studying', 'Minha meta diária': 'My daily goal', 'Meta concluída! Parabéns!': 'Goal reached! Well done!', 'MINHA JORNADA LUNAR': 'MY LUNAR JOURNEY', 'Próxima fase': 'Next phase', 'Nível máximo': 'Maximum level', 'Você alcançou a Lua cheia!': 'You reached the full moon!', 'Você alcançou a Lua cheia! ♡': 'You reached the full moon! ♡', 'Você chegou à Lua cheia!': 'You reached the full moon!', 'Minhas estrelinhas': 'My little stars', 'Pequenas vitórias, grandes jornadas.': 'Small victories, great journeys.', 'Veja sua coleção em Perfil → Minha jornada lunar.': 'See your collection in Profile → My lunar journey.', 'Estudante': 'Student', 'estudante': 'student', 'Feliz': 'Happy', 'Carente': 'Affectionate', 'Triste': 'Sad', 'Bravinha': 'Grumpy', 'Esperançosa': 'Hopeful', 'Animada': 'Excited', 'Que bom ter você por aqui! ♡': "So glad you're here! ♡", 'Au au! Carinho é tão bom!': 'Woof woof! I love cuddles!', 'Minha companhia favorita!': 'My favorite companion!', 'Uma patinha para você!': 'A little paw for you!', 'Mais uma estrelinha! 🌙': 'Another little star! 🌙', 'Au au! Vamos no nosso ritmo?': 'Woof woof! Shall we go at our own pace?', 'Um momento para você': 'A moment for yourself', 'A Luna está por aqui, se quiser estudar.': "Luna is here if you'd like to study.", 'Jornada lunar': 'Lunar journey', 'Que tal reservar um tempinho para seus planos?': 'How about making a little time for your plans?', 'Oi, companhia favorita!': 'Hi, my favorite companion!', 'Uma pequena aventura de estudos nos espera.': 'A little study adventure awaits us.', 'Você está brilhando!': "You're shining!", 'Cuide de você e celebre o que já fez.': "Take care of yourself and celebrate what you've done.", 'Au au! 🐾': 'Woof woof! 🐾', 'Hoje também vale descansar. Estou por aqui.': "It's okay to rest today, too. I'm here.", 'Vamos estudar juntinhos quando puder?': 'Shall we study together when you can?', 'Au? Mais um carinho?': 'Woof? Another cuddle?', 'Adoro sua companhia!': 'I love your company!', 'Vamos ficar juntinhos mais um pouquinho?': 'Can we spend a little more time together?', 'Vamos estudar juntinhos? 🐾': 'Shall we study together? 🐾', 'Preparei nosso cantinho. Venha quando puder.': "I've made our cozy study spot ready. Come when you can.", 'Uma patinha de incentivo': 'A little paw of encouragement', 'Que tal começar com cinco minutinhos?': 'How about starting with five little minutes?', 'Um convite da Luna': 'An invitation from Luna', 'Temos uma nova página para explorar.': 'We have a new page to explore.', 'Au au!': 'Woof woof!', 'Uma pequena sessão já pode fazer diferença.': 'A short session can make a difference.', 'Hora do nosso cantinho': 'Time for our cozy corner', 'Se tiver tempo, vamos abrir os cadernos.': "If you have time, let's open our notebooks.", 'Uma pausa para aprender': 'A moment to learn', 'Você escolhe o ritmo. Eu faço companhia.': "You set the pace. I'll keep you company.", 'Uma nova ofensiva pode começar hoje. ♡': 'A new streak can begin today. ♡', 'Obrigada pelo carinho. ♡': 'Thank you for the cuddle. ♡', 'Podemos começar de novo, juntinhos.': 'We can start again, together.', 'Uma patinha de cada vez.': 'One little paw at a time.', 'Uma nova jornada 🌙': 'A new journey 🌙', 'A sequência acabou, mas seu progresso continua.': 'The streak ended, but your progress is still here.', 'Que tal recomeçar?': 'Ready for a fresh start?', 'Um dia de cada vez, sem pressa.': 'One day at a time, no rush.', 'Uma nova página': 'A new page', 'O que você aprendeu continua com você.': "Everything you've learned stays with you.", 'Pequenos passos': 'Little steps', 'Vamos tentar uma sessão curtinha, se puder?': 'Shall we try a short session if you can?', 'Sempre há um recomeço': "There's always a fresh start", 'A Luna está pronta para fazer companhia.': 'Luna is ready to keep you company.', 'Respire e recomece': 'Breathe and begin again', 'Uma nova oportunidade de estudar está aqui.': 'A new chance to study is here.', 'Humf! Tenho uma aventura de 5 minutinhos para você!': 'Hmph! I have a five-minute adventure for you!', 'Humf... tá bom, aceito carinho. ♡': "Hmph... okay, I'll take a cuddle. ♡", 'Au! Uma trégua para as patinhas?': 'Woof! A little paw truce?', 'Até cachorrinhas bravinhas gostam de carinho.': 'Even grumpy little puppies like cuddles.', 'Humf! 🐾': 'Hmph! 🐾', 'Desafio da Luna: cinco minutinhos de estudo. Topa?': "Luna's challenge: five little minutes of studying. Ready?", 'Operação patinhas!': 'Operation Little Paws!', 'A comandante Luna convida para uma pequena missão.': 'Commander Luna invites you on a little mission.', 'Desafio lunar': 'Lunar challenge', 'Escolha uma matéria e tente uma página, se quiser.': "Choose a subject and try one page, if you'd like.", 'Au au, missão especial!': 'Woof woof, special mission!', 'Vamos fazer uma aventura curtinha?': 'Shall we go on a short adventure?', 'Modo emburradinha': 'Grumpy mode', 'Tenho energia para um desafio de estudo. Você escolhe quando.': "I'm ready for a study challenge. You choose when.", 'Convocação lunar 🌙': 'Lunar mission 🌙', 'A missão de hoje é pequena: aprender algo novo.': "Today's mission is small: learn something new.", 'Olha só! Já estamos construindo nossa jornada. ♡': "Look! We're already building our journey. ♡", 'Que bom estudar com você!': "It's so nice to study with you!", 'Uma estrelinha de carinho!': 'A little star of affection!', 'Estamos indo bem, au au!': "We're doing well, woof woof!", 'Uma estrelinha nasceu ✨': 'A little star is born ✨', 'Seu esforço de hoje já conta.': "Today's effort already counts.", 'Que bom ter você aqui': "So glad you're here", 'Vamos seguir no ritmo que fizer sentido?': 'Shall we keep going at a pace that works for you?', 'Cada sessão é mais um pedacinho da jornada.': 'Every session is another little part of the journey.', 'Uma patinha de esperança': 'A little paw of hope', 'Você já começou. Continue se tiver energia.': "You've already started. Keep going if you have the energy.", 'Vamos juntos?': 'Shall we go together?', 'Seu progresso é feito de pequenos momentos.': 'Your progress is made of little moments.', 'Mais uma página': 'One more page', 'Se quiser continuar, estou por aqui.': "If you'd like to continue, I'm here.", 'Já passamos da metade! Que orgulho!': "We're past halfway! I'm so proud!", 'Au au! Isso merece uma dancinha!': 'Woof woof! That deserves a little dance!', 'Uma estrelinha para você!': 'A little star for you!', 'Que alegria estar aqui!': "I'm so happy to be here!", 'Estamos indo muito bem! ✨': "We're doing so well! ✨", 'Já avançamos bastante. Continue no seu ritmo.': "We've come a long way. Keep going at your own pace.", 'Uma jornada brilhante': 'A bright journey', 'Você já fez muito hoje. Não esqueça de descansar.': "You've done a lot today. Remember to rest.", 'A Luna está animada!': 'Luna is excited!', 'Mais um passinho, se ainda tiver energia.': 'One more little step, if you still have energy.', 'Metade do caminho!': 'Halfway there!', 'Celebre seu progresso, mesmo que pare por hoje.': 'Celebrate your progress, even if you stop for today.', 'Au au! Que orgulho!': "Woof woof! I'm so proud!", 'Seu esforço merece uma comemoração.': 'Your effort deserves a celebration.', 'Mais uma aventura': 'Another adventure', 'Vamos cuidar do foco e das pausas.': "Let's make time for focus and rest.", 'Vamos focar juntinhos?': 'Shall we focus together?', 'Hora de focar': 'Time to focus', 'Um pequeno passo de cada vez.': 'One little step at a time.', 'Tempo de foco': 'Focus time', 'Tudo pronto para começar?': 'Ready to start?', 'Selecionar matéria': 'Select subject', 'Crie uma matéria no Perfil.': 'Create a subject in Profile.', 'Vamos estudar o quê?': 'What shall we study?', 'O que vamos estudar?': 'What shall we study?', 'Nenhuma matéria ativa': 'No active subjects', 'Crie ou restaure uma matéria no Perfil.': 'Create or restore a subject in Profile.', 'Livre': 'Free timer', 'Cronômetro': 'Free timer', 'Contínuo': 'Continuous', 'Hora de descansar': 'Time to rest', 'Descansar também faz parte da jornada.': 'Rest is part of the journey, too.', 'Cronômetro livre': 'Free timer', 'Descanso curto': 'Short break', 'Descanso longo': 'Long break', 'Foco contínuo': 'Continuous focus', 'Tentar salvar novamente': 'Try saving again', 'Pausar': 'Pause', 'Continuar': 'Continue', 'Iniciar descanso': 'Start break', 'Iniciar próximo foco': 'Start next focus', 'Iniciar ciclo': 'Start cycle', 'Iniciar sessão': 'Start session', 'Encerrar ciclo': 'End cycle', 'Encerrar sessão': 'End session', 'Não foi possível salvar.': 'Could not save.', 'Tente novamente. Seu tempo foi preservado.': 'Try again. Your time was preserved.', 'Sessão salva!': 'Session saved!', 'Sessão encerrada.': 'Session ended.', 'Foco contínuo concluído!': 'Continuous focus completed!', 'Cada pequeno passo importa.': 'Every little step matters.', 'Ciclo concluído!': 'Cycle completed!', 'Parabéns por completar seu ciclo!': 'Well done on completing your cycle!', 'Foco concluído!': 'Focus completed!', 'Você conseguiu! Agora merece uma pausa.': 'You did it! Now you deserve a break.', 'Todos os focos concluídos!': 'All focus sessions completed!', 'Você foi incrível! Hora de descansar.': 'You were amazing! Time to rest.', 'Próximo foco disponível': 'Next focus ready', 'Vamos continuar quando quiser.': "Let's continue whenever you're ready.", 'Foco contínuo concluído! Parabéns pelo seu estudo.': 'Continuous focus completed! Well done studying.', 'Ciclo Pomodoro concluído!': 'Pomodoro cycle completed!', 'Foco concluído! Hora de descansar.': 'Focus completed! Time to rest.', 'Descanso concluído! Vamos continuar?': 'Break completed! Shall we continue?', 'Etapa pausada': 'Session paused', 'A Luna vai descansar um pouquinho.': 'Luna will take a little break.', 'Descanso em andamento': 'Break in progress', 'Hora de recarregar nossas energias.': 'Time to recharge our energy.', 'Sessão em andamento': 'Session in progress', 'A Luna está estudando com você!': 'Luna is studying with you!', 'Preferências salvas!': 'Preferences saved!', 'Sem intervalos automáticos. Você pode pausar quando precisar.': 'No automatic breaks. Pause whenever you need.', 'Foco contínuo:': 'Continuous focus:', 'Não foi possível salvar a duração.': 'Could not save the duration.', 'Duração do estudo': 'Study duration', 'Ciclos de foco': 'Focus cycles', 'As preferências são salvas automaticamente. Os descansos não contam como estudo.': 'Preferences are saved automatically. Breaks do not count as study time.', 'Personalizar Pomodoro': 'Customize Pomodoro', 'Pular descanso': 'Skip break', 'Sons ambientes': 'Ambient sounds', 'Silenciar alarme': 'Silence alarm', 'Matéria': 'Subject', 'Selecionar': 'Select', 'Nenhuma opção disponível.': 'No options available.', 'Escolha uma matéria': 'Choose a subject', 'Escolha um período': 'Choose a period', 'Cancelar': 'Cancel', '0 sessões registradas': '0 sessions recorded', 'Todas as matérias · Todos os dias': 'All subjects · All days', 'Todos os dias': 'All days', 'Hoje': 'Today', 'Ontem': 'Yesterday', 'Últimos 7 dias': 'Last 7 days', 'Últimos 30 dias': 'Last 30 days', 'Data específica': 'Specific date', 'Todas as matérias': 'All subjects', 'Período': 'Period', 'Data do filtro': 'Filter date', 'DD/MM/AAAA': 'DD/MM/YYYY', 'Informe uma data válida no formato DD/MM/AAAA.': 'Enter a valid date in DD/MM/YYYY format.', 'Não foi possível carregar as sessões.': 'Could not load sessions.', 'Aplicar filtros': 'Apply filters', 'Limpar filtros': 'Clear filters', 'Filtrar sessões': 'Filter sessions', 'Horas': 'Hours', 'Min.': 'Min.', 'Seg.': 'Sec.', 'Data do estudo': 'Study date', 'Horário de encerramento': 'End time', 'Informe apenas números nos campos de duração.': 'Enter numbers only in the duration fields.', 'Confira as horas, minutos e segundos.': 'Check the hours, minutes and seconds.', 'Não foi possível salvar a sessão.': 'Could not save the session.', 'Sessão atualizada com sucesso!': 'Session updated successfully!', 'Estudo registrado com sucesso!': 'Study session recorded successfully!', 'Editar sessão': 'Edit session', 'Registrar estudo': 'Log study session', 'Todo aprendizado importa.': 'All learning matters.', 'O que você estudou?': 'What did you study?', 'Registre de 1 segundo a 24 horas, respeitando o total da data.': 'Log between 1 second and 24 hours, within the daily limit.', 'Quando você estudou?': 'When did you study?', 'Salvar sessão': 'Save session', 'Cada minuto conta': 'Every minute counts', 'Seu progresso merece ser lembrado.': 'Your progress deserves to be remembered.', 'Não foi possível excluir a sessão.': 'Could not delete the session.', 'Sessão excluída.': 'Session deleted.', 'Excluir sessão?': 'Delete session?', 'Este registro será removido do histórico e das estatísticas. Essa ação não pode ser desfeita.': 'This record will be removed from your history and statistics. This cannot be undone.', 'Confirmar exclusão': 'Confirm deletion', 'Manual': 'Manual', 'Excluir sessão': 'Delete session', 'Nenhuma sessão encontrada': 'No sessions found', 'Sua jornada começa aqui': 'Your journey begins here', 'Experimente alterar os filtros.': 'Try changing the filters.', 'Registre seu primeiro estudo para começar seu diário.': 'Log your first study session to start your journal.', 'Minha dedicação': 'My dedication', 'Meu diário': 'My journal', 'Meu histórico': 'My history', 'Todo minuto faz parte da sua jornada.': 'Every minute is part of your journey.', 'Tempo total': 'Total time', 'Semana': 'Week', 'Dia': 'Day', 'Mês': 'Month', 'Ano': 'Year', 'Meu tempo de estudo': 'My study time', 'Seu esforço ilumina sua jornada.': 'Your effort lights up your journey.', 'Toque em uma barra para explorar.': 'Tap a bar to explore.', 'Nenhum estudo neste período.': 'No study sessions in this period.', 'Sessões agrupadas pelo horário de término.': 'Sessions grouped by end time.', 'Sua evolução ao longo da semana.': 'Your progress throughout the week.', 'Seu ritmo em intervalos de sete dias.': 'Your rhythm in seven-day intervals.', 'Sua evolução ao longo dos meses.': 'Your progress over the months.', 'Meu ritmo de estudo': 'My study rhythm', 'Deslize para ver todos os meses.': 'Swipe to see all months.', 'Toque em uma barra para ver o tempo.': 'Tap a bar to see the time.', 'Minhas matérias': 'My subjects', 'Como você distribuiu seu tempo.': 'How you spent your time.', 'Nenhuma matéria estudada neste período.': 'No subjects studied in this period.', 'Pequenas vitórias': 'Small victories', 'Uma nova oportunidade de aprender está esperando por você.': 'A new chance to learn is waiting for you.', 'Sessões de estudo': 'Study sessions', 'Média por sessão': 'Average per session', 'Seu progresso': 'Your progress', 'Seg': 'Mon', 'Ter': 'Tue', 'Qua': 'Wed', 'Qui': 'Thu', 'Sex': 'Fri', 'Sáb': 'Sat', 'Dom': 'Sun', 'Jan': 'Jan', 'Fev': 'Feb', 'Mar': 'Mar', 'Abr': 'Apr', 'Mai': 'May', 'Jun': 'Jun', 'Jul': 'Jul', 'Ago': 'Aug', 'Set': 'Sep', 'Out': 'Oct', 'Nov': 'Nov', 'Dez': 'Dec', 'Minhas metas': 'My goals', 'Escolha uma imagem de até 15 MB.': 'Choose an image up to 15 MB.', 'Escolha uma imagem JPG, PNG ou WebP.': 'Choose a JPG, PNG or WebP image.', 'A imagem é muito grande. Escolha uma menor.': 'The image is too large. Choose a smaller one.', 'Não foi possível abrir essa imagem.': 'Could not open this image.', 'Como podemos chamar você?': 'What should we call you?', 'Escolha sua foto de perfil': 'Choose your profile photo', 'Não foi possível selecionar a foto. Tente novamente.': 'Could not select the photo. Try again.', 'Não foi possível salvar seu perfil.': 'Could not save your profile.', 'Seu perfil foi atualizado!': 'Your profile has been updated!', 'Escolher foto': 'Choose photo', 'Remover foto': 'Remove photo', 'Salvar': 'Save', 'Editar perfil': 'Edit profile', 'JPG, PNG ou WebP · até 15 MB': 'JPG, PNG or WebP · up to 15 MB', 'A foto é salva somente neste dispositivo.': 'Your photo is saved only on this device.', 'Minha jornada de estudos': 'My study journey', 'Explore sua coleção nos atalhos abaixo.': 'Explore your collection using the shortcuts below.', 'Seus registros e sua foto ficam neste dispositivo. Exporte seus registros em Meus dados.': 'Your records and photo stay on this device. Export your records in My data.', 'Meu perfil': 'My profile', 'Seu cantinho no Lunary.': 'Your cozy corner in Lunary.', 'Tempo acumulado': 'Total study time', 'Minha organização': 'My organization', 'Organize suas disciplinas': 'Organize your subjects', 'Você atingiu essa meta hoje! Aproveite para descansar.': "You've reached this goal today! Take some time to rest.", 'Cada pequeno passo conta. Estude no seu próprio ritmo.': 'Every little step counts. Study at your own pace.', 'Salve para aplicar sua nova meta.': 'Save to apply your new goal.', 'Sua meta foi salva com sucesso!': 'Your goal was saved successfully!', 'Não foi possível salvar sua meta.': 'Could not save your goal.', 'Voltar': 'Back', 'Evolua no seu próprio ritmo.': 'Grow at your own pace.', 'Progresso de hoje': "Today's progress", 'Prévia da meta selecionada': 'Selected goal preview', 'Salvar minha meta': 'Save my goal', 'Meu cantinho ♡': 'My cozy corner ♡', 'Sua jornada de estudos': 'Your study journey', 'Mais configurações em breve.': 'More settings coming soon.', 'Nome da matéria': 'Subject name', 'Nova matéria': 'New subject', 'Criar matéria': 'Create subject', 'Editar matéria': 'Edit subject', 'Salvar alterações': 'Save changes', 'Edite o formulário acima.': 'Edit the form above.', 'Matéria arquivada. Histórico preservado.': 'Subject archived. History preserved.', 'Matéria restaurada!': 'Subject restored!', 'Não foi possível atualizar a matéria. Tente novamente.': 'Could not update the subject. Try again.', 'Matéria atualizada!': 'Subject updated!', 'Matéria criada! ♡': 'Subject created! ♡', 'Não foi possível salvar. Tente novamente.': 'Could not save. Try again.', 'Arquivadas': 'Archived', 'Ativas': 'Active', 'Crie uma matéria para começar.': 'Create a subject to get started.', 'Editar': 'Edit', 'Arquivar': 'Archive', 'Restaurar': 'Restore', 'Cancelar edição': 'Cancel editing', 'Organize seus estudos do seu jeitinho. ♡': 'Organize your studies your own way. ♡', 'Escolha uma cor': 'Choose a color', 'Seu nome ou apelido': 'Your name or nickname', 'Conheça a Luna!': 'Meet Luna!', 'Organize seu tempo de estudo.': 'Organize your study time.', 'Acompanhe sua evolução.': 'Track your progress.', 'Tenha a Luna sempre ao seu lado.': 'Keep Luna by your side.', 'Transforme tempo em progresso.': 'Turn time into progress.', 'Vamos nos conhecer?': "Let's get to know each other!", 'No seu próprio ritmo': 'At your own pace', 'Você poderá alterar sua meta a qualquer momento no Perfil. ♡': 'You can change your goal at any time in Profile. ♡', 'Começar minha jornada': 'Start my journey', 'Não foi possível salvar suas preferências. Tente novamente.': 'Could not save your preferences. Try again.', 'Pular apresentação': 'Skip introduction', 'Salvar backup do Lunary': 'Save Lunary backup', 'Backup exportado com sucesso! ♡': 'Backup exported successfully! ♡', 'Exportação cancelada.': 'Export canceled.', 'Não foi possível exportar o backup.': 'Could not export the backup.', 'Erro ao abrir o seletor de arquivos.': 'Could not open the file picker.', 'Ainda não existe uma cópia de recuperação.': 'There is no recovery copy yet.', 'Não foi possível exportar a cópia de recuperação.': 'Could not export the recovery copy.', 'Importação cancelada.': 'Import canceled.', 'Não foi possível preparar a restauração.': 'Could not prepare the restore.', 'Restauração cancelada. Seus dados continuam intactos.': 'Restore canceled. Your data remains intact.', 'Não foi possível cancelar.': 'Could not cancel.', 'Selecionar backup do Lunary': 'Select Lunary backup', 'Nenhum arquivo selecionado.': 'No file selected.', 'O arquivo ultrapassa 20 MB.': 'The file exceeds 20 MB.', 'Não foi possível ler o arquivo.': 'Could not read the file.', 'Backup válido!': 'Valid backup!', 'Atenção': 'Attention', 'A restauração substituirá os dados atuais do Lunary. Os registros não serão somados.': 'Restoring will replace your current Lunary data. Records will not be merged.', 'Uma cópia dos dados atuais será criada antes da restauração.': 'A copy of your current data will be created before restoring.', 'Confirmar restauração': 'Confirm restore', 'Não foi possível abrir o backup.': 'Could not open the backup.', 'Exportar backup': 'Export backup', 'Salvar uma cópia dos seus dados': 'Save a copy of your data', 'Importar backup': 'Import backup', 'Restaurar uma jornada anterior': 'Restore a previous journey', 'Exportar cópia de recuperação': 'Export recovery copy', 'Dados anteriores à última restauração': 'Data from before the last restore', 'Restauração preparada': 'Restore ready', 'Encerre suas sessões de estudo e reinicie o Lunary.': 'End your study sessions and restart Lunary.', 'Evite criar ou editar registros antes de reiniciar, pois serão substituídos pelo backup.': 'Avoid creating or editing records before restarting, as the backup will replace them.', 'Cancelar restauração': 'Cancel restore', 'Histórico de estudos': 'Study history', 'Matérias personalizadas': 'Custom subjects', 'Perfil e metas': 'Profile and goals', 'Conquistas e fases lunares': 'Achievements and moon phases', 'Acessório equipado da Luna': "Luna's equipped accessory", 'Preferências do Pomodoro': 'Pomodoro preferences', 'Configurações de avisos': 'Alert settings', 'Proteja sua jornada de estudos. ♡': 'Protect your study journey. ♡', 'Sua jornada é preciosa': 'Your journey is precious', 'Guarde uma cópia do seu progresso para não precisar começar do zero.': "Keep a copy of your progress so you don't need to start over.", 'O que será salvo?': 'What will be saved?', 'Backup inválido ou incompatível com esta versão do Lunary.': 'Invalid backup or incompatible with this version of Lunary.', 'Backup inválido, danificado ou incompatível com esta versão.': 'Invalid, damaged or incompatible backup.', 'Não foi possível restaurar. Os dados atuais foram mantidos.': 'Could not restore. Your current data was preserved.', 'Backup restaurado com sucesso! ♡': 'Backup restored successfully! ♡', 'Todos': 'All', 'Disponíveis': 'Available', 'Bloqueados': 'Locked', 'Acordada': 'Awake', 'Estudando': 'Studying', 'Descansando': 'Resting', 'Comemorando': 'Celebrating', 'Acessório inicial': 'Starter accessory', 'Visual da Luna atualizado! ♡': "Luna's look has been updated! ♡", 'Não foi possível salvar o acessório.': 'Could not save the accessory.', 'Já está equipado.': 'Already equipped.', 'Você pode equipar este acessório agora.': 'You can equip this accessory now.', 'Experimentar': 'Try on', 'Trocar pose': 'Change pose', 'Só uma prévia. Seu visual não muda até você equipar.': "Just a preview. Your look won't change until you equip it.", 'Equipar acessório': 'Equip accessory', 'Fechar': 'Close', 'Equipado': 'Equipped', 'Disponível': 'Available', 'Equipar': 'Equip', 'Nenhum acessório nesta categoria.': 'No accessories in this category.', '✦ CAMARIM DA LUNA ✦': "✦  LUNA'S DRESSING ROOM  ✦", 'Uma companheira com seu jeitinho. ♡': 'A companion with your own style. ♡', 'Minha coleção': 'My collection', 'Experimente qualquer acessório. Todos são gratuitos e desbloqueados com seu progresso.': 'Try on any accessory. All are free and unlocked through your progress.', 'Coleira original': 'Original collar', 'Laço rosa': 'Pink bow', 'Óculos de estudante': 'Study glasses', 'Chapéu lunar': 'Moon hat', 'Ossinho': 'Little bone', 'Coroa lunar': 'Moon crown', 'Acessório não encontrado.': 'Accessory not found.', 'Este acessório ainda está bloqueado.': 'This accessory is still locked.', 'Todas': 'All', '✦ SUA JORNADA LUNAR ✦': '✦   YOUR LUNAR JOURNEY   ✦', 'Desbloqueada! ✦': 'Unlocked! ✦', 'Concluídas': 'Completed', 'Bloqueadas': 'Locked', 'Nenhuma conquista neste filtro. Explore as outras categorias!': 'No achievements match this filter. Explore the other categories!', 'Pequenas vitórias iluminam grandes jornadas.': 'Small victories light up great journeys.', 'Prévia da celebração': 'Celebration preview', 'Fases lunares': 'Moon phases', 'Minhas conquistas': 'My achievements', 'Cada medalha conta uma parte da sua história.': 'Each medal tells a part of your story.', 'Categorias': 'Categories', 'A Luna está feliz por acompanhar sua jornada. ♡': 'Luna is happy to be part of your journey. ♡', 'Estudo': 'Study', 'Rotina': 'Routine', 'Especiais': 'Special', 'Lua nova': 'New moon', 'Lua crescente': 'Waxing crescent', 'Quarto crescente': 'First quarter', 'Lua gibosa': 'Waxing gibbous', 'Lua cheia': 'Full moon', 'Primeiros passos': 'First steps', 'Primeira sessão': 'First session', 'Ao luar': 'By moonlight', 'Constelação': 'Constellation', 'Mente curiosa': 'Curious mind', '3 matérias estudadas': '3 subjects studied', 'Ritual de foco': 'Focus ritual', '5 focos Pomodoro completos': '5 completed Pomodoro focus sessions', 'Rotina constante': 'Steady routine', 'Estudante dedicada': 'Dedicated learner', 'Primeiro foco': 'First focus', '1 foco Pomodoro completo': '1 completed Pomodoro focus session', 'Estrela lunar': 'Lunar star', 'Brilho lunar': 'Moonlight glow', 'MEDALHA DESBLOQUEADA': 'MEDAL UNLOCKED', 'E tem mais estrelinhas!': 'And there are more little stars!', '✦ UM MOMENTO PARA CELEBRAR ✦': '✦  A MOMENT TO CELEBRATE  ✦', 'PRÉVIA · não altera seu progresso': 'PREVIEW · does not change your progress', 'Uma nova fase!': 'A new phase!', 'Nova conquista!': 'New achievement!', '“Olha só o quanto crescemos juntos!”': "“Look how much we've grown together!”", 'Continuar minha jornada': 'Continue my journey', 'Preparando sua jornada lunar... ♡': 'Preparing your lunar journey... ♡', 'Tudo pronto! ♡': 'All set! ♡', 'Chuva na janela': 'Rain on the window', 'Chuva suave e constante': 'Soft, steady rain', 'Noite estrelada': 'Starry night', 'Brisa e pequenos grilos': 'Breeze and little crickets', 'Companhia da Luna': "Luna's company", 'Latidos suaves (efeito experimental)': 'Gentle barks (experimental effect)', 'Não foi possível reproduzir ou parar um som. Confira a saída de áudio e tente novamente.': 'Could not play or stop a sound. Check audio output and try again.', 'Ouvir prévia': 'Play preview', 'Não foi possível salvar as preferências.': 'Could not save preferences.', 'Parar prévia': 'Stop preview', 'Sons durante o foco': 'Sounds while focusing', 'Iniciar junto com o estudo': 'Start with study sessions', 'Conheça a Luna': 'Meet Luna', 'Apenas demonstração. Não altera o seu progresso.': 'Preview only. Does not change your progress.', 'Preferência salva! ♡': 'Preference saved! ♡', 'Ative pelo menos um aviso.': 'Enable at least one alert.', 'A Luna está passando para dizer oi! ♡': 'Luna is stopping by to say hi! ♡', 'Teste enviado! ♡': 'Test sent! ♡', 'Não foi possível testar os avisos.': 'Could not test alerts.', 'Preferência salva. ♡': 'Preference saved. ♡', 'Temperamento da Luna': "Luna's mood", 'A Luna reage à sua rotina, mas você sempre pode estudar no seu ritmo.': 'Luna reacts to your routine, but you can always study at your own pace.', 'Modo gentil': 'Gentle mode', 'Desativa as expressões triste e bravinha.': 'Disables sad and grumpy expressions.', 'Conhecer os temperamentos': 'Explore moods', 'Horário (HH:MM)': 'Time (HH:MM)', 'Nenhum lembrete configurado.': 'No reminder set.', 'Teste enviado. Confira a central de notificações.': 'Test sent. Check your notification center.', 'Reprodução avançou. Confira se ouve o alarme de 60 segundos.': 'Playback started. Check whether you hear the 60-second alarm.', 'O player não confirmou avanço. Confira o volume de mídia e os logs.': 'Playback was not confirmed. Check media volume and logs.', 'Alarme silenciado.': 'Alarm silenced.', 'Lembrete cancelado.': 'Reminder canceled.', 'Não foi possível configurar. Confira as permissões do Android.': 'Could not configure. Check Android permissions.', 'Lembretes de estudo': 'Study reminders', 'Receba um convite gentil da Luna no horário escolhido. O humor muda as mensagens. Os próximos 30 dias são programados e renovados ao abrir o app. O Android pode atrasar a entrega.': 'Receive a gentle invitation from Luna at your chosen time. Her mood changes the messages. Reminders for the next 30 days are scheduled and renewed when you open the app. Android may delay delivery.', 'Ativar lembrete diário': 'Enable daily reminder', 'Cancelar lembrete': 'Cancel reminder', 'Testar notificação do Android': 'Test Android notification', 'Testar alarme de 60 segundos': 'Test 60-second alarm', 'Deixe o Lunary do seu jeitinho. ♡': 'Make Lunary your own. ♡', 'Preferências de estudo': 'Study preferences', 'Som ao concluir': 'Completion sound', 'Aviso sonoro ao finalizar uma etapa': 'Sound when a phase ends', 'Vibração': 'Vibration', 'Em dispositivos compatíveis': 'On compatible devices', 'Avisos na tela': 'On-screen alerts', 'Conclusão de foco ou descanso': 'Focus or break completion', 'Manter tela ligada': 'Keep screen awake', 'Durante a contagem do cronômetro': 'While the timer is running', 'Testar avisos': 'Test alerts', 'Ciclos': 'Cycles', 'Altere esses valores na aba Foco. Suas escolhas serão salvas automaticamente.': 'Change these values in the Focus tab. Your choices are saved automatically.', 'Privacidade': 'Privacy', 'Suas preferências e seus registros de estudo ficam armazenados localmente.': 'Your preferences and study records are stored locally.', 'Versão em desenvolvimento': 'Development version', 'Teste de avisos': 'Alert test', 'Informe um horário válido (HH:MM).': 'Enter a valid time (HH:MM).', 'Lembretes diários disponíveis no Android.': 'Daily reminders are available on Android.', 'Permita as notificações nas configurações do Android.': 'Allow notifications in Android settings.', 'Notificações desativadas no Android.': 'Notifications are disabled on Android.', 'Selecione uma matéria.': 'Select a subject.', 'Informe uma duração entre 1 segundo e 24 horas.': 'Enter a duration between 1 second and 24 hours.', 'Informe data DD/MM/AAAA e horário HH:MM válidos.': 'Enter a valid date (DD/MM/YYYY) and time (HH:MM).', 'A sessão não pode terminar no futuro.': 'The session cannot end in the future.', 'Matéria não encontrada.': 'Subject not found.', 'Sessão não encontrada.': 'Session not found.', 'O nome deve ter até 40 caracteres.': 'The name must be 40 characters or fewer.', 'Informe um nome de 1 a 40 caracteres.': 'Enter a name of 1 to 40 characters.', 'Escolha uma cor da paleta.': 'Choose a color from the palette.', 'Período inválido': 'Invalid period', 'som': 'sound', 'aviso visual': 'visual alert', 'permissão de notificações do Android': 'Android notification permission', 'notificação Android': 'Android notification', 'vibração': 'vibration', '1 hora estudada': '1 hour studied', '3 dias consecutivos': '3 consecutive days', '7 dias consecutivos': '7 consecutive days', '10 horas estudadas': '10 hours studied', '50 horas estudadas': '50 hours studied', '100 horas estudadas': '100 hours studied', 'Todo minuto de dedicação faz parte da sua jornada.': 'Every minute of dedication is part of your journey.', 'A prévia termina ao fechar esta janela. Os sons de estudo param ao pausar ou encerrar a sessão.': 'Preview ends when this window closes. Study sounds stop when you pause or end the session.', 'Idioma': 'Language', 'Idioma do aplicativo': 'App language', 'Português (Brasil)': 'Português (Brasil)', 'English': 'English', 'Escolha o idioma do Lunary e das falas da Luna.': "Choose the language for Lunary and Luna's messages.", 'Encerre ou salve qualquer sessão de estudo antes de fechar o aplicativo. O idioma será aplicado ao reabrir.': 'End or save any study session before closing the app. The language will apply when you reopen it.', 'Idioma salvo! Feche e abra o Lunary para aplicar.': 'Language saved! Close and reopen Lunary to apply it.', 'Idioma atual': 'Current language', 'Não foi possível salvar o idioma. Tente novamente.': 'Could not save language. Try again.', 'Idioma selecionado para a próxima abertura': 'Language selected for next launch', 'janeiro': 'January', 'fevereiro': 'February', 'março': 'March', 'abril': 'April', 'maio': 'May', 'junho': 'June', 'julho': 'July', 'agosto': 'August', 'setembro': 'September', 'outubro': 'October', 'novembro': 'November', 'dezembro': 'December', 'dia': 'day', 'dias': 'days', 'matérias': 'subjects', 'sessão': 'session', 'focos': 'focus sessions', 'Prévia de notificação:': 'Notification preview:', 'Sua nova companheira de estudos, pronta para acompanhar cada pequeno passo da sua jornada.': 'Your new study companion, ready to share every little step of your journey.', 'Pode ser seu nome, apelido ou qualquer nome que preferir.': 'It can be your name, nickname, or any name you prefer.', 'Não é necessário criar uma conta. Seus dados ficam neste dispositivo.': 'No account is needed. Your data stays on this device.', 'Escolha quanto tempo gostaria de estudar diariamente.': "Choose how much time you'd like to study each day.", 'Cada sessão, uma pequena conquista.': 'Every session, a little achievement.', 'A prévia termina ao fechar esta janela. Os sons de estudo param nas pausas e descansos.': 'Preview ends when this window closes. Study sounds stop during pauses and breaks.', 'Backup preparado! Feche e abra o Lunary novamente para restaurar seus dados.': 'Backup ready! Close and reopen Lunary to restore your data.', 'O backup não é criptografado. Guarde seu arquivo em um local seguro e não o compartilhe com desconhecidos.': 'The backup is not encrypted. Keep your file in a safe place and do not share it with strangers.', 'Já existe uma matéria com esse nome, inclusive entre as arquivadas.': 'A subject with that name already exists, including archived subjects.'}


def save_language(code):
    if code not in LANGUAGES:
        raise ValueError('Invalid language')
    LANGUAGE_FILE.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with NamedTemporaryFile(mode='w', encoding='utf-8', dir=LANGUAGE_FILE.parent,
                                prefix='.language-', delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(code + '\n')
        os.replace(temporary, LANGUAGE_FILE)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


class _Verbatim(str):
    """Protect a user-entered name when passing it through a UI text helper."""


def verbatim(value):
    return _Verbatim(value) if isinstance(value, str) else value


# Runtime patterns only for known app sentences. Never replace arbitrary words
# inside user-entered names or stored subjects.
PATTERNS = [
    (r'Olá, (.+)!', 'Hello, {0}!'),
    (r'(.+) · (\d+) de 5 corações', '{0} · {1} of 5 hearts'),
    (r'(\d+) dia', '{0} day'), (r'(\d+) dias', '{0} days'),
    (r'Faltam (.+) para sua meta\.', '{0} left to reach your goal.'),
    (r'Faltam (.+) para desbloquear\.', '{0} left to unlock.'),
    (r'Faltam (.+) para (.+)\.', '{0} left until {1}.'),
    (r'Faltam (.+)', '{0} left'),
    (r'Nível (\d+) · (.+)', 'Level {0} · {1}'),
    (r'NÍVEL (\d+) DESBLOQUEADO', 'LEVEL {0} UNLOCKED'),
    (r'NÍVEL (\d+)', 'LEVEL {0}'),
    (r'MINHA JORNADA · NÍVEL (\d+)', 'MY JOURNEY · LEVEL {0}'),
    (r'(\d+) de (\d+) acessórios desbloqueados\.?', '{0} of {1} accessories unlocked'),
    (r'(\d+) horas de dedicação aos estudos', '{0} hours of dedication to study'),
    (r'(\d+)h de estudo', '{0}h of study'),
    (r'(.+) de estudo', '{0} of study'),
    (r'(.+) de dedicação', '{0} of dedication'),
    (r'(.+) estudados', '{0} studied'),
    (r'(.+) · Equipado', '{0} · Equipped'),
    (r'Descanso após foco (\d+) de (\d+)', 'Break after focus {0} of {1}'),
    (r'Foco (\d+) de (\d+)', 'Focus {0} of {1}'),
    (r'(\d+) etapas de foco', '{0} focus stages'),
    (r'(\d+) min de foco · (\d+) min de pausa · (\d+) ciclos', '{0} min focus · {1} min break · {2} cycles'),
    (r'Parabéns! Você estudou (.+)!', 'Well done! You studied {0}!'),
    (r'Foco contínuo: (.+)', 'Continuous focus: {0}'),
    (r'(\d+) sessão registrada', '{0} session recorded'),
    (r'(\d+) sessões registradas', '{0} sessions recorded'),
    (r'(\d+) registro', '{0} record'), (r'(\d+) registros', '{0} records'),
    (r'Meta diária: (.+)', 'Daily goal: {0}'),
    (r'Maior intervalo: (.+)', 'Longest interval: {0}'),
    (r'Horário salvo: (.+)', 'Saved time: {0}'),
    (r'Lembrete diário agendado para aproximadamente (.+)\.', 'Daily reminder scheduled for about {0}.'),
    (r'Não foi possível testar: (.+)', 'Could not test: {0}'),
    (r'Perfil: (.+)', 'Profile: {0}'),
    (r'Sessões: (\d+)', 'Sessions: {0}'),
    (r'Matérias: (\d+)', 'Subjects: {0}'),
    (r'Tempo estudado: (.+)', 'Study time: {0}'),
    (r'(\d+) de (\d+)', '{0} of {1}'),
    (r'([0-9]+[hms](?: [0-9]+[hms])*) de ([0-9]+[hms](?: [0-9]+[hms])*)', '{0} of {1}'),
    (r'(Seg|Ter|Qua|Qui|Sex|Sáb|Dom|Jan|Fev|Mar|Abr|Mai|Jun|Jul|Ago|Set|Out|Nov|Dez)([ :·].+)', '{0}{1}'),
    (r'O total do dia não pode passar de 24h\. Restam (.+) nessa data\.', 'The daily total cannot exceed 24h. {0} remains on that date.'),
    (r'(\d+)/(\d+) (sessões|sessão|dias|matérias|focos)', '{0}/{1} {2}'),
    (r'(\d+) de (\d+) (.+)', '{0} of {1} {2}'),
]
_PATTERNS = [(re.compile(p), replacement) for p, replacement in PATTERNS]


CATALOG.update({
    "Encerre a sessão para trocar o modo ou a matéria.": "End the session to change the mode or subject.",
    "Escolha uma matéria para começar. Cadastre ou restaure uma no Perfil.": "Choose a subject to start. Add or restore one in Profile.",
    "Estude sem intervalos automáticos. Pause, continue ou encerre quando quiser.": "Study without automatic breaks. Pause, resume or end at any time.",
    "Confirmar conclusão": "Acknowledge completion",
    "Voltar ao estudo": "Back to study",
    "Pausado": "Paused", "Estudando": "Studying", "Descansando": "On a break",
    "restantes": "remaining", "estudados": "studied",
    "Não foi possível atualizar o aviso. Confira as notificações do Android.": "Could not update the alert. Check Android notifications.",
    "Um canal do cronômetro está bloqueado no Android.": "A timer notification channel is blocked in Android.",
    "O canal de conclusão está silenciado no Android.": "The completion channel is muted in Android.",
    "Fim do foco": "Focus finished", "Fim do descanso": "Break finished",
    "Alarmes e lembretes": "Alarms and reminders",
    "Verificar alarmes exatos": "Check exact alarms",
    "Notificações do Android": "Android notifications",
    "Alarmes exatos permitidos.": "Exact alarms allowed.",
    "Sem acesso exato, o aviso pode atrasar.": "Without exact alarms, alerts may arrive late.",
    "Confira as permissões nas configurações do Android.": "Check permissions in Android settings.",
    "Permita alarmes exatos para reduzir atrasos com a tela bloqueada. Confira também os canais de som e a economia de bateria.": "Allow exact alarms to reduce delays when the screen is locked. Also check notification sounds and battery saver.",
    "O Android pode atrasar avisos. Confira Alarmes e lembretes nas configurações do Lunary.": "Android may delay alerts. Check Alarms and reminders in Lunary settings.",
    "Notificações desativadas. Revise os avisos nas configurações do Lunary.": "Notifications disabled. Check alerts in Lunary settings.",
    "Descanso curto": "Short break",
    "Descanso longo": "Long break",
    "Alarme de fim do foco": "Focus end alarm",
    "Alarme de fim do descanso": "Break end alarm",
    "Parar alarme": "Stop alarm",
    "Permitir": "Allow",
    "Para avisar você no momento certo, o Lunary precisa de permissão para alarmes e lembretes. Assim, você poderá receber alertas mesmo com a tela bloqueada.": "To alert you at the right time, Lunary needs permission for alarms and reminders. This lets you receive alerts even with the screen locked.",
    "Escolha a duração. Ao concluir, o estudo é salvo e o alarme avisa você.": "Choose a duration. When finished, your study is saved and the alarm alerts you.",
})


MAX_TR_PATTERN_LEN = 2048
MAX_TR_DEPTH = 4


def tr(value, _depth=0):
    if isinstance(value, _Verbatim):
        return str(value)
    if LANGUAGE != 'en' or not isinstance(value, str) or not value:
        return value
    key = ' '.join(value.split())
    if key in CATALOG:
        return CATALOG[key]
    if _depth >= MAX_TR_DEPTH or len(key) > MAX_TR_PATTERN_LEN:
        return value
    # Calendar date captions (the editable date format is intentionally unchanged).
    match = re.fullmatch(r'(?:(Hoje|Ontem), )?(\d{1,2}) de (janeiro|fevereiro|março|abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro)(?: de (\d{4}))?', key)
    if match:
        prefix, day, month, year = match.groups()
        return ((tr(prefix, _depth + 1) + ', ') if prefix else '') + f'{tr(month, _depth + 1)} {day}' + (f', {year}' if year else '')
    for pattern, replacement in _PATTERNS:
        match = pattern.fullmatch(key)
        if match:
            values = list(match.groups())
            # A greeting or profile label may include an arbitrary user name.
            if pattern.pattern.startswith(('Olá,', 'Perfil:')):
                return replacement.format(*values)
            return replacement.format(*(tr(v, _depth + 1) for v in values))
    # Known composite tooltips: translate catalog entries only, never IDs.
    if ' — ' in value:
        parts = value.split(' — ')
        if all(' '.join(part.split()) in CATALOG for part in parts):
            return ' — '.join(tr(part, _depth + 1) for part in parts)
    if ', ' in value and all(part in CATALOG for part in value.split(', ')):
        return ', '.join(tr(part, _depth + 1) for part in value.split(', '))
    return value

# LUNARY_I18N_LIVE_V1
CATALOG['Idioma atualizado! ♡'] = 'Language updated! ♡'
CATALOG['Concluir sessão'] = 'Finish session'

class _SourceText:
    def __init__(self, raw):
        self.raw = raw


class LiveTranslations:
    """Guarda o texto de origem de controles persistentes, não o estado do timer."""
    def __init__(self):
        self._bindings = {}

    def source(self, raw):
        return _SourceText(raw)

    def _remember(self, control, attr, raw):
        import weakref
        key = (id(control), attr)
        try:
            ref = weakref.ref(control, lambda _r: self._bindings.pop(key, None))
        except TypeError:
            ref = lambda: control
        self._bindings[key] = (ref, raw, getattr(control, attr, None))

    def make(self, constructor, first_attr, *args, **kwargs):
        originals = {}
        args = list(args)
        if args and first_attr and isinstance(args[0], _SourceText):
            originals[first_attr] = args[0].raw
            args[0] = tr(args[0].raw)
        for key, value in list(kwargs.items()):
            if isinstance(value, _SourceText):
                originals[key] = value.raw
                kwargs[key] = tr(value.raw)
        control = constructor(*args, **kwargs)
        for attr, raw in originals.items():
            if isinstance(raw, str):
                self._remember(control, attr, raw)
        return control

    def set(self, control, attr, raw):
        setattr(control, attr, tr(raw))
        if isinstance(raw, str):
            self._remember(control, attr, raw)
        else:
            self._bindings.pop((id(control), attr), None)

    def refresh(self):
        for key, (ref, raw, previous) in list(self._bindings.items()):
            control = ref()
            attr = key[1]
            if control is None:
                self._bindings.pop(key, None)
                continue
            # Um valor alterado fora do catálogo (nome de matéria, relógio,
            # entrada do usuário etc.) não deve ser restaurado ao valor inicial.
            if getattr(control, attr, None) != previous:
                self._bindings.pop(key, None)
                continue
            self.set(control, attr, raw)


def activate_language(code):
    global LANGUAGE
    save_language(code)
    LANGUAGE = code


def language_card(page, on_changed=None):
    import flet as ft
    from styles.appearance import get_palette
    p = get_palette(page.theme_mode == ft.ThemeMode.DARK)
    heading = ft.Text('', size=18, weight=ft.FontWeight.BOLD, color=p.text, expand=True)
    description = ft.Text('', size=12, color=p.muted)
    current = ft.Text('', size=12, color=p.muted)
    status = ft.Text('', size=12, color=p.accent)
    choices = []

    def refresh():
        heading.value = tr('Idioma do aplicativo')
        description.value = tr('Escolha o idioma do Lunary e das falas da Luna.')
        current.value = tr('Idioma atual') + ': ' + LANGUAGES[LANGUAGE]
        for code, button in choices:
            button.disabled = code == LANGUAGE

    def handler(code):
        async def select(e):
            if code == LANGUAGE:
                return
            try:
                activate_language(code)
            except OSError:
                status.value = tr('Não foi possível salvar o idioma. Tente novamente.')
                status.color = p.pink_text
                page.update()
                return
            refresh()
            status.value = tr('Idioma atualizado! ♡')
            status.color = p.accent
            if on_changed is not None:
                on_changed()
            page.update()
        return select

    for code, label in LANGUAGES.items():
        choices.append((code, ft.TextButton(label, on_click=handler(code))))
    refresh()
    return ft.Container(bgcolor=p.surface, border_radius=20, padding=15,
        content=ft.Column(spacing=8, controls=[
            ft.Row(spacing=9, controls=[ft.Icon(ft.Icons.LANGUAGE, color=p.accent, size=24), heading]),
            description,
            ft.Row(wrap=True, spacing=5, controls=[button for _, button in choices]),
            current, status,
        ]))

# LUNARY_CHART_V2
CATALOG.update({
    'Total no período': 'Total in period',
    'Melhor intervalo': 'Best interval',
})

# LUNARY_0_1_17
CATALOG.update({
    'Lembrete diário configurado': 'Daily reminder configured',
    'Lembrete desativado': 'Reminder disabled',
    'Salvar novo horário': 'Save new time',
    'Confirme abaixo para salvar o horário.': 'Confirm below to save the time.',
    'Escolher horário': 'Choose time',
    'Confirmar': 'Confirm',
    'Versão': 'Version',
    'Desenvolvimento': 'Development',
    'Desenvolvido com dedicação, criatividade e muitas estrelinhas.': 'Made with dedication, creativity and many little stars.',
    'A política de privacidade pública e o contato de suporte serão disponibilizados antes do lançamento.': 'The public privacy policy and support contact will be available before launch.',
    'Créditos': 'Credits',
    'Sobre o Lunary': 'About Lunary',
    'Vamos organizar seus estudos?': 'Ready to organize your studies?',
    'Crie ou reative uma matéria para começar.': 'Create or reactivate a subject to get started.',
    'Seu progresso começa aqui': 'Your progress starts here',
    'Registre um estudo ou escolha outro período para ver suas estatísticas.': 'Log a study session or choose another period to see your statistics.',
    'Suas primeiras estrelinhas': 'Your first little stars',
    'Nenhuma conquista neste filtro.': 'No achievements in this filter.',
    'Cada sessão aproxima você de uma conquista. Veja as medalhas em Todas.': 'Every session brings you closer to an achievement. See the badges under All.',
    'Experimente outra categoria ou filtro.': 'Try another category or filter.',
    'Cada sessão aproxima você de uma conquista.': 'Every session brings you closer to an achievement.',
    'Descubra seu jeito de estudar': 'Discover your way to study',
    'Escolha um modo na aba Foco e acompanhe a Luna durante a sessão.': 'Choose a mode in the Focus tab and spend the session with Luna.',
    'Conte o tempo sem definir uma duração.': 'Track time without setting a duration.',
    'Defina uma duração e estude até o cronômetro terminar.': 'Set a duration and study until the timer ends.',
    'Alterne períodos de foco e descanso.': 'Alternate focus and break periods.',
    'Temperamentos da Luna': 'Luna’s moods',
    'A Luna reage à sua rotina. Ative o modo gentil se preferir.': 'Luna reacts to your routine. Enable gentle mode if you prefer.',
    'Acessórios e conquistas': 'Accessories and achievements',
    'Desbloqueie acessórios, medalhas e fases lunares conforme progride.': 'Unlock accessories, badges and moon phases as you progress.',
})


CATALOG.update({
    "Não foi possível proteger o progresso. Retome para tentar novamente.": "Could not protect your progress. Resume to try again.",
    "Não foi possível recuperar o estudo anterior. Reinicie o Lunary para tentar novamente.": "Could not recover your previous study. Restart Lunary to try again.",
    "Estudo recuperado! Confira o tempo salvo no Histórico.": "Study recovered! Check the saved time in History.",
})


# Backup completo 0.1.18
CATALOG.update({
    "Backup completo: foto, idioma, tema e preferências incluídos.": "Full backup: photo, language, theme and preferences included.",
    "Backup antigo: foto, idioma, tema e preferências extras atuais serão mantidos.": "Older backup: your current photo, language, theme and extra preferences will be kept.",
    "Temperamento e modo gentil da Luna": "Luna's mood and gentle mode",
    "Idioma e tema": "Language and theme",
    "Foto de perfil": "Profile photo",
    "Sons ambientes e volumes": "Ambient sounds and volumes",
    "Horário do lembrete diário": "Daily reminder time",
    "Progresso de estudo já salvo": "Saved study progress",
    "Permissões do Android precisam ser concedidas no novo aparelho. A sessão em andamento é salva como estudo interrompido até o último registro de segurança.": "Android permissions must be granted on the new device. An ongoing session is saved as interrupted study up to the last checkpoint.",
    "Restauração incompleta. Reinicie o Lunary para concluir com segurança.": "Restore incomplete. Restart Lunary to finish safely.",
})

# Restauração imediata 0.1.18
CATALOG.update({
    "Encerre o estudo em andamento antes de restaurar.": "End your current study session before restoring.",
    "Já existe uma restauração pendente. Reinicie o Lunary.": "A restore is already pending. Restart Lunary.",
    "Dados gravados. Feche e reabra o Lunary para carregar todas as preferências.": "Data saved. Close and reopen Lunary to load all preferences.",
    "Feche e reabra o Lunary para concluir a restauração. Não inicie novos estudos.": "Close and reopen Lunary to finish restoring. Do not start new study sessions.",
    "Encerre qualquer estudo antes de confirmar. Os dados serão restaurados agora; depois, reabra o Lunary.": "End any study session before confirming. Your data will be restored now; then reopen Lunary.",
    "Encerre qualquer estudo antes de confirmar. O Lunary atualizará suas telas após a restauração.": "End any study session before confirming. Lunary will refresh its screens after restoring your data.",
})


# Local data management (0.1.18).
CATALOG.update({
    "Gerenciamento de dados": "Manage data",
    "Restaurar configurações padrão": "Reset settings to defaults",
    "Mantenha seu histórico e perfil": "Keep your history and profile",
    "Apagar todos os dados": "Erase all data",
    "Comece uma nova jornada": "Start a new journey",
    "Apagar todos os dados locais?": "Erase all local data?",
    "Restaurar configurações padrão?": "Reset settings to defaults?",
    "Palavra de confirmação": "Confirmation word",
    "Digite exatamente a palavra indicada para confirmar.": "Type the indicated word exactly to confirm.",
    "APAGAR": "DELETE",
    "Apagar definitivamente": "Erase permanently",
    "Restaurar configurações": "Reset settings",
    "Esta ação apaga histórico, matérias personalizadas, foto, perfil, conquistas, acessórios e a cópia de recuperação interna. Backups que você exportou não serão apagados. Exporte um backup antes, se quiser guardar sua jornada.": "This erases history, custom subjects, photo, profile, achievements, accessories and the internal recovery copy. Exported backups are not erased. Export a backup first if you want to keep your journey.",
    "A meta, o tema, o cronômetro, os sons, os avisos e o modo gentil voltarão ao padrão. Seu nome, foto, idioma, histórico, matérias, conquistas e acessório equipado serão preservados.": "Your goal, theme, timer, sounds, alerts and gentle mode return to their defaults. Your name, photo, language, history, subjects, achievements and equipped accessory will be kept.",
    "Configurações padrão restauradas.": "Default settings restored.",
    "Dados locais apagados com sucesso.": "Local data erased successfully.",
    "Alteração incompleta. Reinicie o Lunary para concluir com segurança.": "Change incomplete. Restart Lunary to finish safely.",
    "Digite a palavra de confirmação para apagar os dados.": "Enter the confirmation word to erase your data.",
    "Encerre o estudo em andamento antes de alterar seus dados.": "End the current study session before changing your data.",
    "Não foi possível alterar os dados.": "Could not change your data.",
    "Operação inválida.": "Invalid operation.",
})

# Paginação do histórico (0.1.19).
CATALOG.update({"Anterior": "Previous", "Próxima": "Next", "Página": "Page"})

# LUNARY_0120_MEDIUM
CATALOG.update({'Pequenos passos': 'Little steps', 'Florescendo': 'Blooming', 'Órbita constante': 'Steady orbit', 'Universo de dedicação': 'Universe of dedication', 'Mestre do tempo': 'Time master', 'Exploradora do saber': 'Knowledge explorer', 'Chuva de estrelas': 'Star shower', 'Além da Lua': 'Beyond the Moon', 'Horizontes infinitos': 'Endless horizons', 'Uma jornada lunar': 'A lunar journey', '10 sessões de estudo': '10 study sessions', '25 horas estudadas': '25 hours studied', '14 dias consecutivos': '14 consecutive days', '30 dias consecutivos': '30 consecutive days', '25 focos Pomodoro completos': '25 completed Pomodoro focus sessions', '5 matérias estudadas': '5 subjects studied', '100 sessões de estudo': '100 study sessions', '250 horas estudadas': '250 hours studied', '500 horas estudadas': '500 hours studied', '1.000 horas estudadas': '1,000 hours studied', 'sessões': 'sessions', 'Instagram da desenvolvedora': 'Developer’s Instagram', 'Não foi possível abrir o Instagram. Procure por @manuflorenca.': 'Could not open Instagram. Search for @manuflorenca.'})

# Lunary 0.1.20 — prioridade essencial
CATALOG.update({
    "Cronômetro de estudo": "Study timer",
    "Estudo em andamento": "Study in progress",
    "Sair do Lunary?": "Exit Lunary?",
    "Você pode voltar quando quiser.": "You can come back anytime.",
    "Sair": "Exit",
    "Há um estudo em andamento. Use o botão Início do Android para minimizar o Lunary.": "A study is in progress. Use Android's Home button to minimize Lunary.",
})

# LUNARY_0120_HIGH
CATALOG.update({
    "Criar backup": "Create backup",
    "Restaurar backup": "Restore backup",
    "Proteja sua jornada": "Protect your journey",
    "Armazenamento local": "Local storage",
    "Backup e restauração": "Backup and restore",
    "Cópia de segurança": "Safety copy",
})

CATALOG.update({
    "Tempo decorrido": "Elapsed time",
    "Tempo restante": "Time remaining",
    "Conte o tempo até encerrar. As pausas não entram no total.": "Count up until you finish. Pauses are excluded.",
    "Escolha a duração. Ao zerar, o estudo é salvo sem alarme.": "Choose a duration. At zero, your study is saved silently.",
    "Alterne foco e descanso. Só o foco conta como estudo.": "Alternate focus and breaks. Only focus counts as study.",
    "O tempo está parado. Continue ou encerre para salvar o estudo.": "Time is paused. Resume or finish to save your study.",
})

CATALOG.update({
    "Calendário de estudos": "Study calendar",
    "Estudos da semana": "This week's study", "Melhor dia": "Best day",
    "Menos": "Less", "Mais": "More",
    "Uma nova semana com a Luna": "A new week with Luna",
})

# Insígnias Lunares. Os IDs salvos no SQLite são independentes do idioma.
CATALOG.update({
    'Fases': 'Phases', 'Meu universo de conquistas': 'My achievement universe',
    'Cada pequena vitória ilumina uma nova estrela.': 'Every little win lights up a new star.',
    'Insígnias': 'Badges', 'Última insígnia': 'Latest badge', 'Sua primeira insígnia': 'Your first badge',
    'Missões da semana': 'Weekly missions', 'Jornada do mês': 'Monthly journey',
    'Missões concluídas': 'Completed missions', 'Dias restantes': 'Days left', 'Termina hoje': 'Ends today',
    'As missões de períodos anteriores aparecerão aqui.': 'Past missions will appear here.',
    'Ver mais': 'See more', 'Concluída': 'Completed', 'Recompensa': 'Reward',
    'Raridade': 'Rarity', 'Exploração': 'Exploration', 'Sazonais': 'Seasonal', 'Filtros': 'Filters',
    'Comum': 'Common', 'Incomum': 'Uncommon', 'Rara': 'Rare', 'Épica': 'Epic',
    'Lendária': 'Legendary', 'Celestial': 'Celestial', 'Em progresso': 'In progress',
    'Reconhecida em': 'Recognized on', 'Desbloqueada': 'Unlocked', 'Bloqueada': 'Locked',
    'Título': 'Title', 'Acessório': 'Accessory', 'Título do perfil': 'Profile title', 'Sem título': 'No title',
    'Ganhe títulos com as insígnias da Luna.': 'Earn titles with Luna’s badges.',
    'Aprendiz Lunar': 'Lunar Apprentice', 'Companheiro da Luna': 'Luna’s Companion',
    'Guardião das Estrelas': 'Star Keeper', 'Explorador de Constelações': 'Constellation Explorer',
    'Mestre do Foco': 'Focus Master', 'Lenda do Universo Lunary': 'Legend of Lunary',
    'Luz do Festival': 'Festival Light', 'Festival das Estrelas': 'Star Festival', 'Luar de festa': 'Festive Moon',
    'Pequeno começo': 'Small beginnings', 'Acumule 10 minutos': 'Study for 10 minutes in total',
    'Órbita azul': 'Blue orbit', 'Acumule 5 horas': 'Study for 5 hours in total',
    'Céu iluminado': 'Bright sky', 'Estude em 3 dias diferentes': 'Study on 3 different days',
    'Constelação crescente': 'Growing constellation', 'Estude em 7 dias diferentes': 'Study on 7 different days',
    'Pulso lunar': 'Lunar pulse', 'Complete 20 focos Pomodoro': 'Finish 20 Pomodoro focus periods',
    'Volta completa': 'Full orbit', 'Complete um ciclo Pomodoro sem pular etapas, incluindo o descanso final':
        'Finish a Pomodoro cycle without skipping any steps, including the final break',
    'Imersão lunar': 'Lunar immersion', 'Registre 1 hora em uma única sessão': 'Log one hour in a single session',
    'Voo livre': 'Free flight', 'Salve um estudo no modo Livre': 'Save a Free mode session',
    'Na medida': 'Just right', 'Alcance a meta diária atual em um dia': 'Reach your current daily goal in one day',
    'Estilo da Luna': 'Luna’s style', 'Equipe um acessório diferente da coleira original':
        'Equip an accessory other than the original collar',
    'Diário lunar': 'Lunar diary', 'Adicione um estudo manualmente': 'Add a manual session',
    'Novos caminhos': 'New paths', 'Estude em Livre, Contínuo e Pomodoro': 'Try Free, Continuous and Pomodoro modes',
    'Passos na Lua': 'Moonwalk', 'Estude 180 minutos': 'Study for 180 minutes',
    'Fragmento de luar': 'Moonlight shard', 'Quatro amanheceres': 'Four sunrises',
    'Estude em 4 dias diferentes': 'Study on 4 different days', 'Estrela de menta': 'Mint star',
    'Ritmo de foco': 'Focus rhythm', 'Complete 4 focos Pomodoro': 'Finish 4 Pomodoro focus periods',
    'Cristal de foco': 'Focus crystal', 'Viagem lunar': 'Lunar voyage', 'Estude 15 horas': 'Study for 15 hours',
    'Lua de ouro': 'Golden moon', 'Mapa do céu': 'Sky map', 'Estude em 12 dias diferentes': 'Study on 12 different days',
    'Mapa estelar': 'Star chart', 'Entre órbitas': 'Between orbits',
    'Estude em 4 semanas diferentes': 'Study in 4 different weeks', 'Aurora lunar': 'Lunar aurora',
    'Nova conquista desbloqueada!': 'Achievement unlocked!',
    'A Luna está orgulhosa do seu progresso.': 'Luna is proud of your progress.',
})

CATALOG.update({
    'Você desbloqueou {n} conquistas!': 'You unlocked {n} achievements!',
    'Você desbloqueou': 'You unlocked', 'Continuar': 'Continue',
    'Nova conquista!': 'New achievement!', 'Uma nova fase!': 'A new phase!',
    'PRÉVIA · não altera seu progresso': 'PREVIEW · does not change your progress',
})

CATALOG.update({
    'UM MOMENTO PARA CELEBRAR': 'A MOMENT TO CELEBRATE',
    'Conquistas': 'Achievements', 'Coleção': 'Collection', 'Missões': 'Missions',
    'Restam {n} dias': '{n} days left', 'Termina amanhã': 'Ends tomorrow',
})

CATALOG.update({
    'Sons para acompanhar sua concentração.': 'Sounds to help you concentrate.',
    'Chuva suave': 'Gentle rain', 'Gotas leves na janela': 'Soft drops on the window',
    'Chuva intensa': 'Heavy rain', 'Uma cortina de chuva': 'A curtain of rain',
    'Floresta': 'Forest', 'Vento entre as folhas': 'Wind through the leaves',
    'Ondas do mar': 'Ocean waves', 'O vai e vem da maré': 'The rhythm of the tide',
    'Lareira': 'Fireplace', 'Madeira crepitando': 'Crackling firewood',
    'Noite tranquila': 'Quiet night', 'Brisa e grilos ao longe': 'A breeze and distant crickets',
    'Ruído branco': 'White noise', 'Som uniforme e claro': 'A clear, steady sound',
    'Ruído marrom': 'Brown noise', 'Um fundo mais grave': 'A deeper background hum',
    'Latidos suaves de vez em quando': 'Occasional soft barks',
    'Usar no foco': 'Play during focus', 'Prévia': 'Preview', 'Selecionado': 'Selected',
    'Reproduzir': 'Play', 'Reproduzindo': 'Playing',
    'Carregando áudio…': 'Loading audio…',
    'O Windows ainda não confirmou a posição do áudio.': 'Windows has not confirmed the audio position yet.',
    'O som acompanha o estudo e pausa nos intervalos.': 'Sound follows your session and pauses during breaks.',
    'Fora do foco, a prévia termina ao sair.': 'Outside focus, the preview stops when you close this screen.',
    'Arquivo de som indisponível.': 'Sound file unavailable.',
    'Não foi possível tocar o som. Confira a saída de áudio e tente novamente.':
        'Could not play sound. Check your audio output and try again.',
})

CATALOG.update({
    'Diagnóstico de alarmes': 'Alarm diagnostics',
    'Notificações': 'Notifications',
    'Ativadas': 'Enabled',
    'Desativadas': 'Disabled',
    'Indisponível': 'Unavailable',
    'Alarmes exatos': 'Exact alarms',
    'Permitidos': 'Allowed',
    'Restritos': 'Restricted',
    'Canal de alarmes': 'Alarm channel',
    'Bloqueado': 'Blocked',
    'Silenciado': 'Muted',
    'Ativo': 'Active',
    'Volume de alarmes': 'Alarm volume',
    'Zerado': 'Muted (0%)',
    'Não Perturbe': 'Do Not Disturb',
    'Bloqueia alarmes': 'Blocks alarms',
    'Bateria em segundo plano': 'Background battery',
    'Sem restrição': 'Unrestricted',
    'Otimizado': 'Optimized',
    'Configurações verificáveis prontas para alarmes.': 'Verifiable settings are ready for alarms.',
    'Notificações desativadas nas configurações do Android.': 'Notifications are disabled in Android settings.',
    'Alarmes exatos desativados: o Android pode atrasar avisos com a tela bloqueada.':
        'Exact alarms are disabled: Android may delay alerts when the screen is locked.',
    'O canal de alarmes está bloqueado no Android.': 'The alarm channel is blocked in Android.',
    'O volume de alarmes do celular está zerado.': 'Device alarm volume is muted (0).',
    'O modo Não Perturbe (silêncio total) está bloqueando alarmes.':
        'Do Not Disturb (total silence) is blocking alarms.',
    'Otimização de bateria ativa: alguns fabricantes podem atrasar alarmes em segundo plano.':
        'Battery optimization is active: some manufacturers may delay background alarms.',
    'Confira as configurações de bateria do Android.': 'Check Android battery settings.',
    'Permita alarmes exatos para reduzir atrasos com a tela bloqueada. Confira também o volume de alarmes, os canais de notificação e a economia de bateria.':
        'Allow exact alarms to reduce delays when the screen is locked. Also check alarm volume, notification channels, and battery optimization.',
    'Restrições exclusivas de alguns fabricantes (como suspensão profunda ou início automático) não podem ser consultadas pelo aplicativo e dependem das configurações do aparelho.':
        'Manufacturer-specific restrictions (such as deep sleep or auto-start) cannot be queried by the app and depend on device settings.',
    'Receba um convite gentil da Luna no horário escolhido. Ao cumprir 100% da meta diária, os lembretes restantes do dia são cancelados automaticamente e retomam no dia seguinte.':
        'Receive a gentle invitation from Luna at your chosen time. Once you reach 100% of your daily goal, remaining reminders for today are canceled automatically and resume tomorrow.',
    'Sem acessório': 'No accessory',
    'Retirar acessório': 'Remove accessory',
    'Visual padrão': 'Default look',
    'Visual padrão da Luna': "Luna's default look",
    'Visual padrão ativo': 'Default look active',
    'Visual padrão já está ativo.': 'Default look is already active.',
    'Mantém a coleira e o pingente lunar': 'Keeps the collar and moon pendant',
    'Retira o acessório atual mantendo a coleira original da Luna.':
        "Removes the current accessory while keeping Luna's original collar.",
    'Acessório retirado. Luna voltou ao visual padrão! ♡':
        'Accessory removed. Luna is back to her default look! ♡',
    'Seu estudo foi restaurado com sucesso.':
        'Your study session was restored successfully.',
    'Sessão concluída em segundo plano e salva no Histórico! ♡':
        'Session finished in the background and saved to History! ♡',
    'Matéria anterior': 'Previous subject',
    'Não foi possível restaurar o estudo na tela. Seu tempo continua protegido.':
        'Could not restore the session on screen. Your study time remains protected.',
    'Ainda não foi possível restaurar na tela. Seu tempo continua protegido.':
        'Still unable to restore on screen. Your study time remains protected.',
    'Tentar novamente': 'Try again',
    'Diagnóstico técnico': 'Technical diagnostics',
    'Ver diagnóstico técnico (anonimizado)': 'View technical diagnostics (anonymized)',
    'Relatório técnico sem dados pessoais (sem nome, matérias ou credenciais).':
        'Technical report without personal data (no name, subjects, or credentials).',
    'Copiar diagnóstico': 'Copy diagnostics',
    'Diagnóstico copiado!': 'Diagnostics copied!',
    'Fechar': 'Close',
})
