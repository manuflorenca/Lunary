# LUNARY_DARKMODE_SECUNDARIAS_V1
# LUNARY_I18N_V1
from services.i18n import tr
from styles.appearance import secondary_colors

import sqlite3
import flet as ft

from datetime import datetime

from styles import colors

from services.statistics import duration_label
from services.data_management import RESET_SUCCESS, DELETE_SUCCESS, INCOMPLETE

from services.backup import (
    MAX_BYTES,
    PENDING,
    RECOVERY,
    export_backup,
    decode_backup,
    cancel_restore,
    read_limited,
)


def backup_view(page: ft.Page, on_back, picker, on_restore, on_manage):

    colors = secondary_colors(page)

    selected_raw = None

    # ==========================
    # COMPONENTES DINÂMICOS
    # ==========================

    message = ft.Text(
        tr(""),
        size=13,
        color=colors.PRIMARY,
        visible=False,
    )

    confirmation = ft.Column(
        visible=False,
        spacing=12,

        horizontal_alignment=(
            ft.CrossAxisAlignment.STRETCH
        ),
    )

    pending_area = ft.Column(
        visible=False,
        spacing=12,

        horizontal_alignment=(
            ft.CrossAxisAlignment.STRETCH
        ),
    )

    def show_message(text, error=False):

        message.value = tr(text)

        message.visible = bool(text)

        message.color = (
            colors.ERROR

            if error

            else colors.PRIMARY
        )

    # ==========================
    # COMPONENTES AUXILIARES
    # ==========================

    def button(
        label,
        action,
        background=None,
        foreground=None,
    ):

        return ft.Container(
            bgcolor=background or colors.PRIMARY,
            border_radius=16,
            padding=14,
            alignment=ft.Alignment.CENTER,
            on_click=action,

            content=ft.Text(
                tr(label),
                size=14,
                weight=ft.FontWeight.BOLD,
                color=foreground or colors.BUTTON_TEXT,
                text_align=ft.TextAlign.CENTER,
            ),
        )

    def menu_card(title, subtitle, icon, action, danger=False):

        return ft.Container(
            bgcolor=colors.WHITE,
            border_radius=18,
            padding=14,
            on_click=action,

            content=ft.Row(
                spacing=12,

                controls=[

                    ft.Container(
                        bgcolor=colors.DUSTY_ROSE if danger else colors.SECONDARY,
                        border_radius=14,
                        padding=12,

                        content=ft.Icon(
                            icon,
                            color=colors.ERROR if danger else colors.PRIMARY,
                            size=25,
                        ),
                    ),

                    ft.Column(
                        expand=True,
                        spacing=4,

                        controls=[

                            ft.Text(
                                tr(title),
                                size=15,
                                weight=ft.FontWeight.BOLD,
                                color=colors.ERROR if danger else colors.TEXT_PRIMARY,
                            ),

                            ft.Text(
                                tr(subtitle),
                                size=12,
                                color=colors.TEXT_SECONDARY,
                            ),
                        ],
                    ),

                    ft.Icon(
                        ft.Icons.CHEVRON_RIGHT,
                        color=colors.ERROR if danger else colors.PRIMARY,
                    ),
                ],
            ),
        )

    # ==========================
    # SALVAR ARQUIVO
    # ==========================

    async def save_file(raw, prefix):

        filename = (
            prefix
            + datetime.now().strftime(
                "%Y-%m-%d_%H-%M-%S"
            )
            + ".json"
        )

        path = await picker.save_file(
            dialog_title="Salvar backup do Lunary",
            file_name=filename,

            file_type=(
                ft.FilePickerFileType.CUSTOM
            ),

            allowed_extensions=["json"],

            src_bytes=raw,
        )

        if path:

            show_message(
                "Backup exportado com sucesso! ♡"
            )

        else:

            show_message(
                "Exportação cancelada."
            )

    # ==========================
    # EXPORTAR DADOS
    # ==========================

    async def export_data(e):

        e.control.disabled = True

        page.update()

        try:

            raw = export_backup()

            await save_file(
                raw,
                "lunary_backup_",
            )

        except (
            OSError,
            ValueError,
            sqlite3.Error,
        ) as error:

            print(
                "Erro na exportação:",
                error,
            )

            show_message(
                "Não foi possível exportar o backup.",
                error=True,
            )

        except Exception as error:

            print(error)

            show_message(
                "Erro ao abrir o seletor de arquivos.",
                error=True,
            )

        finally:

            e.control.disabled = False

            page.update()

    # ==========================
    # EXPORTAR CÓPIA ANTERIOR
    # ==========================

    async def export_recovery(e):

        e.control.disabled = True

        page.update()

        try:

            if not RECOVERY.exists():

                show_message(
                    "Ainda não existe uma "
                    "cópia de recuperação."
                )

                return

            raw = read_limited(RECOVERY)

            decode_backup(raw)

            await save_file(
                raw,
                "lunary_recuperacao_",
            )

        except Exception as error:

            print(
                "Erro na recuperação:",
                error,
            )

            show_message(
                "Não foi possível exportar "
                "a cópia de recuperação.",
                error=True,
            )

        finally:

            e.control.disabled = False

            page.update()

    # ==========================
    # ATUALIZAR ESTADO
    # ==========================

    def refresh_pending():

        pending_area.visible = PENDING.exists()

        import_card.disabled = PENDING.exists()

        recovery_card.disabled = (
            not RECOVERY.exists()
        )

        recovery_card.opacity = (
            1.0
            if RECOVERY.exists()
            else 0.55
        )

    # ==========================
    # CANCELAR IMPORTAÇÃO
    # ==========================

    async def cancel_import(e):

        nonlocal selected_raw

        selected_raw = None

        confirmation.controls = []

        confirmation.visible = False

        show_message(
            "Importação cancelada."
        )

        page.update()

    # ==========================
    # CONFIRMAR RESTAURAÇÃO
    # ==========================

    restore_busy = False

    async def confirm_import(e):

        nonlocal selected_raw, restore_busy

        if selected_raw is None or restore_busy:

            return

        restore_busy = True
        try:
            result = on_restore(selected_raw)
            if result == "Backup restaurado com sucesso! ♡" or result == "Restauração incompleta. Reinicie o Lunary para concluir com segurança.":
                # The app has refreshed or switched to its safe fallback screen.
                selected_raw = None
                return
            show_message(result or "Não foi possível preparar a restauração.", error=True)
        except (OSError, ValueError, sqlite3.Error) as error:
            print("Erro na restauração pela interface:", error)
            show_message(str(error) if isinstance(error, ValueError) else
                         "Não foi possível preparar a restauração.", error=True)
        finally:
            restore_busy = False
        refresh_pending()
        page.update()

    # ==========================
    # CANCELAR RESTAURAÇÃO
    # ==========================

    async def cancel_pending(e):

        try:

            cancel_restore()

            refresh_pending()

            show_message(
                "Restauração cancelada. "
                "Seus dados continuam intactos."
            )

        except OSError:

            show_message(
                "Não foi possível cancelar.",
                error=True,
            )

        page.update()

    # ==========================
    # IMPORTAR ARQUIVO
    # ==========================

    async def import_data(e):

        nonlocal selected_raw

        if PENDING.exists():

            return

        selected_raw = None

        confirmation.controls = []

        confirmation.visible = False

        e.control.disabled = True

        page.update()

        try:

            files = await picker.pick_files(
                dialog_title="Selecionar backup do Lunary",

                allow_multiple=False,

                file_type=(
                    ft.FilePickerFileType.CUSTOM
                ),

                allowed_extensions=["json"],

                with_data=True,
            )

            if not files:

                show_message(
                    "Nenhum arquivo selecionado."
                )

                return

            file = files[0]

            if file.size is not None and file.size > MAX_BYTES:

                raise ValueError(
                    "O arquivo ultrapassa 20 MB."
                )

            raw = file.bytes

            if raw is None and file.path:

                raw = read_limited(file.path)

            if raw is None:

                raise ValueError(
                    "Não foi possível ler o arquivo."
                )

            data = decode_backup(raw)

            selected_raw = raw

            sessions = data["study_sessions"]

            total = sum(
                row["duration"]
                for row in sessions
            )

            profile = data["app_settings"][0]

            name = (
                profile["display_name"]
                or "Estudante"
            )

            # Prévia antes de restaurar

            confirmation.controls = [

                ft.Container(
                    bgcolor=colors.SECONDARY,
                    border_radius=24,
                    padding=16,

                    content=ft.Column(
                        spacing=12,

                        controls=[

                            ft.Icon(
                                ft.Icons.CHECK_CIRCLE_OUTLINE,
                                size=36,
                                color=colors.SUCCESS,
                            ),

                            ft.Text(
                                tr("Backup válido!"),
                                size=20,
                                weight=ft.FontWeight.BOLD,
                                color=colors.TEXT_PRIMARY,
                            ),

                            ft.Text(
                                tr(file.name),
                                size=12,
                                color=colors.PRIMARY,
                            ),

                            ft.Text(
                                tr(f"Perfil: {name}"),
                                size=14,
                            ),

                            ft.Text(
                                tr(f"Sessões: {len(sessions)}"),
                                size=14,
                            ),

                            ft.Text(
                                tr(f"Matérias: "
                                f"{len(data['subjects'])}"),
                                size=14,
                            ),

                            ft.Text(
                                tr("Tempo estudado: "
                                + duration_label(total)),
                                size=14,
                            ),

                            ft.Divider(
                                color=colors.DIVIDER,
                            ),

                            ft.Text(
                                tr("Atenção"),
                                size=16,
                                weight=ft.FontWeight.BOLD,
                                color=colors.ERROR,
                            ),

                            ft.Text(
                                tr("A restauração substituirá "
                                "os dados atuais do Lunary. "
                                "Os registros não serão somados."),

                                size=13,
                                color=colors.TEXT_PRIMARY,
                            ),

                            ft.Text(
                                tr("Uma cópia dos dados atuais "
                                "será criada antes da restauração."),

                                size=12,
                                color=colors.TEXT_SECONDARY,
                            ),

                            ft.Text(
                                tr("Backup completo: foto, idioma, tema e preferências incluídos." if "extras" in data else
                                   "Backup antigo: foto, idioma, tema e preferências extras atuais serão mantidos."),
                                size=12, color=colors.TEXT_SECONDARY,
                            ),

                            ft.Text(tr("Encerre qualquer estudo antes de confirmar. O Lunary atualizará suas telas após a restauração."),
                                    size=12, color=colors.TEXT_SECONDARY),

                            button(
                                "Confirmar restauração",
                                confirm_import,
                                background=colors.DANGER_BG,
                                foreground="#FFFFFF",
                            ),

                            button(
                                "Cancelar",
                                cancel_import,
                                background=colors.WHITE,
                                foreground=colors.PRIMARY,
                            ),
                        ],
                    ),
                ),
            ]

            confirmation.visible = True

            show_message("")

        except ValueError as error:

            show_message(
                str(error),
                error=True,
            )

        except Exception as error:

            print(
                "Erro na importação:",
                error,
            )

            show_message(
                "Não foi possível abrir o backup.",
                error=True,
            )

        finally:

            refresh_pending()

            page.update()

    # ==========================
    # CARTÕES DE AÇÕES
    # ==========================

    export_card = menu_card(
        "Criar backup",
        "Salvar uma cópia dos seus dados",
        ft.Icons.DOWNLOAD,
        export_data,
    )

    import_card = menu_card(
        "Restaurar backup",
        "Restaurar uma jornada anterior",
        ft.Icons.UPLOAD,
        import_data,
    )

    recovery_card = menu_card(
        "Exportar cópia de recuperação",
        "Dados anteriores à última restauração",
        ft.Icons.SHIELD_OUTLINED,
        export_recovery,
    )

    # ==========================
    # RESTAURAÇÃO PENDENTE
    # ==========================

    pending_area.controls = [

        ft.Container(
            bgcolor=colors.MOON_GOLD,
            border_radius=20,
            padding=16,

            content=ft.Column(
                spacing=10,

                controls=[

                    ft.Text(
                        tr("Restauração preparada"),
                        size=18,
                        weight=ft.FontWeight.BOLD,
                    ),

                    ft.Text(
                        tr("Encerre suas sessões de estudo "
                        "e reinicie o Lunary."),
                        size=14,
                    ),

                    ft.Text(
                        tr("Evite criar ou editar registros "
                        "antes de reiniciar, pois serão "
                        "substituídos pelo backup."),

                        size=13,
                    ),

                    button(
                        "Cancelar restauração",
                        cancel_pending,
                        background=colors.WHITE,
                        foreground=colors.PRIMARY,
                    ),
                ],
            ),
        ),
    ]

    refresh_pending()

    # ==========================
    # DADOS INCLUÍDOS
    # ==========================

    included = [

        "Histórico de estudos",
        "Matérias personalizadas",
        "Perfil e metas",
        "Conquistas e fases lunares",
        "Acessório equipado da Luna",
        "Preferências do Pomodoro",
        "Configurações de avisos",
        "Foto de perfil",
        "Idioma e tema",
        "Temperamento e modo gentil da Luna",
        "Sons ambientes e volumes",
        "Horário do lembrete diário",
        "Progresso de estudo já salvo",
    ]

    included_controls = [

        ft.Row(
            spacing=8,

            controls=[

                ft.Icon(
                    ft.Icons.CHECK_CIRCLE_OUTLINE,
                    color=colors.SUCCESS,
                    size=18,
                ),

                ft.Text(
                    tr(item),
                    size=13,
                    expand=True,
                    color=colors.TEXT_PRIMARY,
                ),
            ],
        )

        for item in included
    ]

    # Separate confirmation panel. Neither opening the panel nor typing a word
    # modifies the data; only the explicit final action calls the service.
    manage_area = ft.Column(visible=False, spacing=12,
                           horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
    manage_operation = None
    manage_busy = False
    manage_phrase = tr("APAGAR")
    manage_input = ft.TextField(label=tr("Palavra de confirmação"),
                                hint_text=manage_phrase, value="", visible=False)
    manage_help = ft.Text(tr("Digite exatamente a palavra indicada para confirmar."),
                          size=13, color=colors.TEXT_SECONDARY, visible=False)
    manage_note = ft.Text(size=13, color=colors.TEXT_SECONDARY)
    manage_title = ft.Text(size=18, weight=ft.FontWeight.BOLD, color=colors.TEXT_PRIMARY)

    async def close_manage(e):
        nonlocal manage_operation
        if manage_busy:
            return
        manage_operation = None
        manage_input.value = ""
        manage_area.visible = False
        page.update()

    async def confirm_manage(e):
        nonlocal manage_busy
        if manage_busy or manage_operation is None:
            return
        value = (manage_input.value or "").strip()
        if manage_operation == "delete" and value != manage_phrase:
            return
        manage_busy = True
        manage_confirm.disabled = True
        try:
            result = on_manage(manage_operation, value)
            if result in (RESET_SUCCESS, DELETE_SUCCESS, INCOMPLETE):
                return
            manage_note.value = tr(result or "Não foi possível alterar os dados.")
        except (OSError, ValueError, sqlite3.Error) as error:
            print("Lunary (gerenciamento de dados):", error)
            manage_note.value = tr(str(error) if isinstance(error, ValueError) else
                                   "Não foi possível alterar os dados.")
        finally:
            manage_busy = False
            manage_confirm.disabled = (manage_operation == "delete" and
                                       (manage_input.value or "").strip() != manage_phrase)
            manage_confirm.opacity = 0.55 if manage_confirm.disabled else 1.0
        page.update()

    manage_confirm = button("Confirmar", confirm_manage)

    async def manage_changed(e):
        manage_confirm.disabled = (manage_busy or
            (manage_input.value or "").strip() != manage_phrase)
        manage_confirm.opacity = 0.55 if manage_confirm.disabled else 1.0
        page.update()

    manage_input.on_change = manage_changed

    def open_manage(operation):
        nonlocal manage_operation
        if manage_busy:
            return
        manage_operation = operation
        deleting = operation == "delete"
        manage_title.value = tr("Apagar todos os dados locais?" if deleting else "Restaurar configurações padrão?")
        manage_note.value = tr(
            "Esta ação apaga histórico, matérias personalizadas, foto, perfil, conquistas, acessórios e a cópia de recuperação interna. Backups que você exportou não serão apagados. Exporte um backup antes, se quiser guardar sua jornada."
            if deleting else
            "A meta, o tema, o cronômetro, os sons, os avisos e o modo gentil voltarão ao padrão. Seu nome, foto, idioma, histórico, matérias, conquistas e acessório equipado serão preservados.")
        manage_input.value = ""
        manage_input.visible = deleting
        manage_help.visible = deleting
        manage_confirm.content.value = tr("Apagar definitivamente" if deleting else "Restaurar configurações")
        manage_confirm.bgcolor = colors.DANGER_BG if deleting else colors.PRIMARY
        manage_confirm.content.color = "#FFFFFF" if deleting else colors.BUTTON_TEXT
        manage_confirm.disabled = deleting
        manage_confirm.opacity = 0.55 if deleting else 1.0
        manage_area.visible = True
        page.update()

    async def open_reset(e):
        open_manage("reset")

    async def open_delete(e):
        open_manage("delete")

    manage_area.controls = [manage_title, manage_note, manage_input, manage_help, manage_confirm,
                            button("Cancelar", close_manage, colors.WHITE, colors.PRIMARY)]
    management = ft.Column(spacing=10, controls=[
            ft.Text(tr("Gerenciamento de dados"), size=18, weight=ft.FontWeight.BOLD,
                    color=colors.TEXT_PRIMARY),
            menu_card("Restaurar configurações padrão", "Mantenha seu histórico e perfil", ft.Icons.SETTINGS_OUTLINED, open_reset),
            menu_card("Apagar todos os dados", "Comece uma nova jornada", ft.Icons.DELETE_OUTLINE, open_delete, danger=True),
            manage_area,
        ])

    details_body = ft.Column(visible=False, spacing=8, controls=[
        *included_controls,
        ft.Text(tr("Permissões do Android precisam ser concedidas no novo aparelho. A sessão em andamento é salva como estudo interrompido até o último registro de segurança."),
                size=12, color=colors.TEXT_SECONDARY),
    ])
    details_icon = ft.Icon(ft.Icons.EXPAND_MORE, color=colors.PRIMARY)

    async def toggle_details(e):
        details_body.visible = not details_body.visible
        details_icon.name = ft.Icons.EXPAND_LESS if details_body.visible else ft.Icons.EXPAND_MORE
        page.update()

    details_card = ft.Container(bgcolor=colors.WHITE, border_radius=20, padding=16,
        content=ft.Column(spacing=10, controls=[
            ft.Container(on_click=toggle_details, content=ft.Row(controls=[
                ft.Icon(ft.Icons.SHIELD_OUTLINED, color=colors.PRIMARY),
                ft.Text(tr("O que será salvo?"), size=16, weight=ft.FontWeight.BOLD,
                        color=colors.TEXT_PRIMARY, expand=True),
                details_icon,
            ])),
            details_body,
        ]))

    # ==========================
    # INTERFACE COMPLETA
    # ==========================

    return ft.Column(
        expand=True,
        spacing=16,
        scroll=ft.ScrollMode.AUTO,

        horizontal_alignment=(
            ft.CrossAxisAlignment.STRETCH
        ),

        controls=[

            ft.Row(
                spacing=4,

                controls=[

                    ft.IconButton(
                        icon=ft.Icons.CHEVRON_LEFT,
                        icon_color=colors.PRIMARY,
                        on_click=on_back,
                    ),

                    ft.Text(
                        tr("Meus dados"),
                        size=28,
                        weight=ft.FontWeight.BOLD,
                        color=colors.TEXT_PRIMARY,
                        expand=True,
                    ),
                ],
            ),

            ft.Text(
                tr("Proteja sua jornada de estudos. ♡"),
                size=14,
                color=colors.TEXT_SECONDARY,
            ),

            # Cartão da Luna

            ft.Container(
                bgcolor=colors.SECONDARY,
                border_radius=28,
                padding=20,

                content=ft.Column(
                    spacing=10,

                    horizontal_alignment=(
                        ft.CrossAxisAlignment.CENTER
                    ),

                    controls=[

                        ft.Container(bgcolor=colors.WHITE, border_radius=24, padding=13,
                            content=ft.Icon(ft.Icons.SHIELD_OUTLINED, size=38, color=colors.PRIMARY)),

                        ft.Text(
                            tr("Proteja sua jornada"),
                            size=21,
                            weight=ft.FontWeight.BOLD,
                            color=colors.PRIMARY,
                            text_align=ft.TextAlign.CENTER,
                        ),

                        ft.Text(
                            tr("Guarde uma cópia do seu "
                            "progresso para não precisar "
                            "começar do zero."),

                            size=14,
                            color=colors.TEXT_SECONDARY,
                            text_align=ft.TextAlign.CENTER,
                        ),
                        ft.Container(bgcolor=colors.WHITE, border_radius=12, padding=8,
                            content=ft.Row(spacing=6, controls=[
                                ft.Icon(ft.Icons.LOCK_OUTLINE, size=16, color=colors.PRIMARY),
                                ft.Text(tr("Armazenamento local"), size=12, color=colors.TEXT_PRIMARY, expand=True),
                            ])),
                    ],
                ),
            ),

            ft.Text(tr("Backup e restauração"), size=18, weight=ft.FontWeight.BOLD,
                    color=colors.TEXT_PRIMARY),
            export_card,

            import_card,

            message,

            confirmation,

            pending_area,

            ft.Text(tr("Cópia de segurança"), size=18, weight=ft.FontWeight.BOLD,
                    color=colors.TEXT_PRIMARY),
            recovery_card,
            details_card,
            management,

            ft.Container(
                bgcolor=colors.WHITE,
                border_radius=20,
                padding=16,

                content=ft.Row(
                    spacing=10,

                    controls=[

                        ft.Icon(
                            ft.Icons.LOCK_OUTLINE,
                            color=colors.PRIMARY,
                        ),

                        ft.Text(
                            tr("O backup não é criptografado. "
                            "Guarde seu arquivo em um "
                            "local seguro e não o compartilhe "
                            "com desconhecidos."),

                            size=12,
                            color=colors.TEXT_SECONDARY,
                            expand=True,
                        ),
                    ],
                ),
            ),
        ],
    )
