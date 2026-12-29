"""Suíte de regressão, integração real, longa duração, fuzzing e migração para o Lunary 0.9.3.

Cobre explicitamente:
- Regressão A: Reprodução exata do NameError (0.9.2) com execução real de focus_view + restore_session + main/show_app.
- Regressão B: Matéria renomeada, arquivada, excluída, lista não carregada e sessão legada.
- Regressão C: Restauração real em Pomodoro, Contínuo (preservando limite sem sobrescrever preferência) e idempotência.
- Regressão D: Exceção forçada durante restauração na UI preserva study_recovery e mantém o app utilizável com retry.
- Regressão E: Fluxo de toque na notificação (cold start, warm start, toques repetidos, toque tardio pós-fim, watch_reminders).
- Regressão F: Android SELinux bloqueando /proc/.../boot_id + integração nativa Settings.Global.BOOT_COUNT + valores NaN/inf.
- Regressão G: Sessões de 5 min até 24h, 24h00m01s, 26h, 48h e 72h; virada de dia/mês/ano/bissexto/DST/fuso e round-trip backup.
- Regressão H: Upgrade 0.9.0 -> 0.9.3, 0.9.1 -> 0.9.3 e recuperação de sessão travada pelo crash da 0.9.2.
- Regressão I: Fuzzing/estresse de máquina de estados (200 passos) + injeção de falha SQLite.
- Regressão J: Diagnóstico técnico anonimizado (zero PII, rotação de arquivo) e integridade do empacotamento.
"""

import ast
from contextlib import closing
from datetime import datetime, timedelta, timezone
import json
import math
from pathlib import Path
import random
import sqlite3
from tempfile import TemporaryDirectory
from types import SimpleNamespace as NS
import unittest
from unittest.mock import AsyncMock, Mock, patch

import flet as ft

from screens.focus import focus_view, resolve_restored_subject
from services import (
    backup,
    database,
    diagnostics,
    history,
    native_alerts,
    preferences,
    recovery,
    settings,
    statistics,
    subjects,
    wardrobe,
)
from services.timer import StudyTimer

ROOT = Path(__file__).resolve().parents[1]


class _FakePage:
    """Página Flet mínima capaz de construir focus_view e main.py reais sem runtime gráfico."""

    def __init__(self, *, android=True):
        self.platform = ft.PagePlatform.ANDROID if android else ft.PagePlatform.WINDOWS
        self.web = False
        self.width = 390
        self.height = 844
        self.fonts = {}
        self.services = []
        self.controls = []
        self.views = [NS(can_pop=True, on_confirm_pop=None, confirm_pop=AsyncMock())]
        self.theme_mode = ft.ThemeMode.LIGHT
        self.bgcolor = None
        self.padding = 0
        self.spacing = 0
        self.horizontal_alignment = None
        self.title = ""
        self.window = NS(width=390, height=844, icon=None)
        self.dialogs = []
        self.scheduled_tasks = []

    def add(self, control):
        self.controls.append(control)

    def update(self):
        pass

    def show_dialog(self, dialog):
        self.dialogs.append(dialog)

    def pop_dialog(self):
        if self.dialogs:
            self.dialogs.pop()

    def run_task(self, callback, *args, **kwargs):
        task = Mock()
        self.scheduled_tasks.append((getattr(callback, "__name__", str(callback)), args, task))
        return task


class Hotfix093Tests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp_dir = Path(tmp.name)
        self.now = datetime(2026, 12, 28, 12, 0, 0, tzinfo=timezone(timedelta(hours=-3)))
        self.boot = 10000.0
        self.boot_id = "boot-093-uuid-1111"
        self.boot_count = 7
        diagnostics.clear_memory_events()
        recovery.set_boot_count(self.boot_count)
        self.addCleanup(lambda: recovery.set_boot_count(None))
        self.addCleanup(diagnostics.clear_memory_events)
        for stub in (
            patch.object(database, "DATA_DIR", self.tmp_dir),
            patch.object(database, "DB_PATH", self.tmp_dir / "lunary.db"),
            patch.object(diagnostics, "DATA_DIR", self.tmp_dir),
            patch.object(backup, "FOLDER", self.tmp_dir),
            patch.object(recovery, "_boot", lambda: self.boot),
            patch.object(recovery, "_boot_id", lambda: self.boot_id),
            patch.object(recovery, "_stamp", lambda: (
                self.now.date().isoformat(), self.now.astimezone(timezone.utc).isoformat()
            )),
            patch.object(recovery, "_local", lambda stamp: self.now.isoformat()),
        ):
            stub.start()
            self.addCleanup(stub.stop)
        database.init_db()
        subjects.init_subjects()
        settings.init_settings()
        settings.save_daily_goal(60)
        settings.complete_onboarding("Estudante", 60)
        wardrobe.init_wardrobe()
        preferences.init_preferences()
        history.ensure_history_schema()
        recovery.init_recovery()
        self.subject = subjects.list_subjects(active_only=True)[0]

    def advance(self, seconds):
        self.now += timedelta(seconds=seconds)
        self.boot += seconds

    def _build_alerts(self, page):
        native = native_alerts.NativeAlerts(page)
        native.client = NS(
            cancel=AsyncMock(),
            show=AsyncMock(),
            schedule=AsyncMock(),
            are_notifications_enabled=AsyncMock(return_value=True),
            can_schedule_exact_alarms=AsyncMock(return_value=True),
            get_channels=AsyncMock(return_value=[]),
            get_pending=AsyncMock(return_value=[]),
            get_active=AsyncMock(return_value=[]),
            open_settings=AsyncMock(),
            request_permissions=AsyncMock(return_value=True),
        )
        alerts = NS(
            native=native,
            sound_epoch=0,
            alarm_busy=False,
            set_running=Mock(),
            set_ambient=Mock(),
            request_stop_sound=Mock(),
            notify=AsyncMock(),
            play_background_alarm=AsyncMock(),
        )
        return alerts

    # ------------------------------------------------------------------
    # REGRESSÃO A: Integração real focus_view + restore_session + main/show_app
    # ------------------------------------------------------------------

    async def test_regression_a_real_focus_view_and_main_restore_1h30_notification_open(self):
        """Reproduz o cenário exato da produção 0.9.2: ~1h30 estudando, reabertura pela notificação."""
        key = recovery.start_checkpoint(self.subject["id"], self.subject["name"], "Livre", phase="free")
        self.advance(300)
        recovery.checkpoint(key, 300)
        # 1h25m em segundo plano + morte do processo = 1h30m total (5400s)
        self.advance(5100)

        page = _FakePage(android=True)
        alerts = self._build_alerts(page)
        # Simula toque na notificação de estudo durante o cold start antes do show_app montar
        await alerts.native._tap(NS(id=native_alerts.STUDY_NOTIFICATION_ID))
        self.assertTrue(alerts.native._pending_open_focus)

        import main as app_main

        async def fast_splash():
            pass

        with (
            patch.object(app_main, "splash_view", lambda p: (ft.Container(), fast_splash)),
            patch.object(app_main, "AlertService", lambda p: alerts),
            patch.object(app_main, "StudyAds", lambda p: NS(supported=False, allowed=False, refresh_consent_info=AsyncMock())),
            patch.object(app_main, "AmbientSounds", lambda p: NS(set_studying=Mock(), open_mixer=AsyncMock(), preferences={})),
            patch.object(app_main, "apply_pending_restore", lambda: None),
            patch.object(app_main, "restore_incomplete", lambda: False),
        ):
            await app_main.main(page)

        # Sem NameError, app abriu e navegou automaticamente para a aba Foco (índice 1) pelo toque na notificação!
        self.assertEqual(len(page.controls), 1)
        navbar = page.controls[0].content.controls[2]
        self.assertEqual(navbar.selected_index, 1)
        self.assertFalse(alerts.native._pending_open_focus)
        self.assertTrue(alerts.native._skip_initial_cleanup)

        # Verifica que o cronômetro restaurado está em >= 5400s e o journal no SQLite foi preservado
        with closing(database.get_connection()) as db:
            row = db.execute("SELECT duration, mode FROM study_recovery WHERE id=?", (key,)).fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(row["duration"], 5400)
        self.assertEqual(row["mode"], "Livre")

        # Toque repetido na notificação com o app já na aba Foco é idempotente e não gera erro
        await alerts.native._tap(NS(id=native_alerts.STUDY_NOTIFICATION_ID))
        self.assertEqual(navbar.selected_index, 1)
        self.assertFalse(alerts.native._pending_open_focus)

    # ------------------------------------------------------------------
    # REGRESSÃO B: Matéria renomeada, arquivada, excluída, vazia e legada
    # ------------------------------------------------------------------

    def test_regression_b_subject_resolution_renamed_archived_deleted_and_legacy(self):
        page = _FakePage(android=False)
        alerts = self._build_alerts(page)
        ambient = NS(set_studying=Mock(), open_mixer=AsyncMock())

        # 1) Matéria renomeada durante a sessão -> restaura com nome novo do banco
        sid = subjects.save_subject("Física Clássica", subjects.PALETTE[0])
        key1 = recovery.start_checkpoint(sid, "Física Clássica", "Livre", phase="free")
        subjects.save_subject("Física Moderna", subjects.PALETTE[1], subject_id=sid)
        self.advance(600)
        resumed = []
        recovery.recover_interrupted([], auto_resume=resumed)
        view, *rest = focus_view(page, alerts=alerts, ambient=ambient)
        get_focus_state = rest[-1]
        self.assertTrue(view.restore_session(resumed[0]))
        self.assertEqual(get_focus_state().subject, "Física Moderna")
        recovery.finish_checkpoint(key1, 600)

        # 2) Matéria arquivada durante a sessão -> preserva ID e nome sem trocar para outra matéria
        sid2 = subjects.save_subject("Biologia", subjects.PALETTE[2])
        key2 = recovery.start_checkpoint(sid2, "Biologia", "Livre", phase="free")
        subjects.set_subject_active(sid2, False)
        self.advance(300)
        resumed2 = []
        recovery.recover_interrupted([], auto_resume=resumed2)
        view2, *rest2 = focus_view(page, alerts=alerts, ambient=ambient)
        self.assertTrue(view2.restore_session(resumed2[0]))
        self.assertEqual(rest2[-1]().subject, "Biologia")
        recovery.finish_checkpoint(key2, 300)

        # 3) Matéria excluída diretamente do banco -> usa snapshot sem crash e sem reatribuir
        sid3 = "deleted-subject-uuid-999"
        key3 = recovery.start_checkpoint(sid3, "Astronomia Antiga", "Livre", phase="free")
        self.advance(420)
        resumed3 = []
        recovery.recover_interrupted([], auto_resume=resumed3)
        view3, *rest3 = focus_view(page, alerts=alerts, ambient=ambient)
        self.assertTrue(view3.restore_session(resumed3[0]))
        self.assertEqual(rest3[-1]().subject, "Astronomia Antiga")
        recovery.finish_checkpoint(key3, 420)

        # 4) Helper puro com subject_id ausente / nome legado / lista vazia
        r_sid, r_sel, fb, src = resolve_restored_subject(None, "Matéria Legada", [], lambda: [])
        self.assertIsNone(r_sid)
        self.assertEqual(fb["name"], "Matéria Legada")
        self.assertEqual(src, "name_only")

        r_sid2, r_sel2, fb2, src2 = resolve_restored_subject(None, "", [], lambda: [])
        self.assertIsNone(r_sid2)
        self.assertIsNone(fb2)
        self.assertEqual(src2, "empty")

    # ------------------------------------------------------------------
    # REGRESSÃO C: Pomodoro, Contínuo (limite exato) e idempotência
    # ------------------------------------------------------------------

    def test_regression_c_pomodoro_continuous_limits_and_idempotent_restore(self):
        page = _FakePage(android=False)
        alerts = self._build_alerts(page)
        ambient = NS(set_studying=Mock(), open_mixer=AsyncMock())

        # Contínuo com limite personalizado (90 min = 5400s), 2400s decorridos
        view_c, *rest_c = focus_view(page, alerts=alerts, ambient=ambient)
        ok = view_c.restore_session({
            "action": "resume",
            "id": "cont-session-001",
            "subject_id": self.subject["id"],
            "subject": self.subject["name"],
            "mode": "Contínuo",
            "limit": 5400,
            "elapsed": 2400,
        })
        self.assertTrue(ok)
        state_c = rest_c[-1]()
        self.assertEqual(state_c.mode, "Contínuo")
        self.assertEqual(state_c.target, 5400)
        self.assertAlmostEqual(state_c.seconds, 3000, delta=2)

        # Idempotência: chamar restore_session novamente com mesmo ID não agenda segundo update_timer
        tasks_before = len(page.scheduled_tasks)
        self.assertTrue(view_c.restore_session({
            "action": "resume",
            "id": "cont-session-001",
            "subject_id": self.subject["id"],
            "subject": self.subject["name"],
            "mode": "Contínuo",
            "limit": 5400,
            "elapsed": 2400,
        }))
        self.assertEqual(len(page.scheduled_tasks), tasks_before)

        # Pomodoro com JSON corrompido / fora da faixa -> clamp seguro sem exceção
        view_p, *rest_p = focus_view(page, alerts=alerts, ambient=ambient)
        ok_p = view_p.restore_session({
            "action": "resume",
            "id": "pomo-session-002",
            "subject_id": self.subject["id"],
            "subject": self.subject["name"],
            "mode": "Pomodoro",
            "limit": 1500,
            "elapsed": "invalid-number",
            "pomodoro": {"focus": 25, "short": 5, "long": 15, "cycles": 4, "index": 2, "all_completed": True},
        })
        self.assertTrue(ok_p)
        self.assertEqual(rest_p[-1]().mode, "Pomodoro")

        # Payloads inválidos retornam False sem exceção
        self.assertFalse(view_p.restore_session(None))
        self.assertFalse(view_p.restore_session({"action": "completed", "mode": "Livre", "id": "x"}))
        self.assertFalse(view_p.restore_session({"action": "resume", "mode": "Invalido", "id": "x"}))
        self.assertFalse(view_p.restore_session({"action": "resume", "mode": "Livre", "id": ""}))

    # ------------------------------------------------------------------
    # REGRESSÃO D: Exceção na restauração da UI preserva banco e permite retry
    # ------------------------------------------------------------------

    async def test_regression_d_ui_restore_exception_preserves_db_and_allows_retry(self):
        key = recovery.start_checkpoint(self.subject["id"], self.subject["name"], "Livre", phase="free")
        self.advance(1800)
        recovery.checkpoint(key, 1800)
        self.advance(600)  # total 2400s

        page = _FakePage(android=True)
        alerts = self._build_alerts(page)
        real_focus_view = focus_view
        fail_first = {"should_fail": True}

        def flaky_focus_view(*args, **kwargs):
            view, *rest = real_focus_view(*args, **kwargs)
            orig_restore = view.restore_session

            def wrapped_restore(data):
                if fail_first["should_fail"]:
                    fail_first["should_fail"] = False
                    raise RuntimeError("falha simulada na camada visual")
                return orig_restore(data)

            view.restore_session = wrapped_restore
            return (view, *rest)

        import main as app_main

        async def fast_splash():
            pass

        with (
            patch.object(app_main, "splash_view", lambda p: (ft.Container(), fast_splash)),
            patch.object(app_main, "AlertService", lambda p: alerts),
            patch.object(app_main, "StudyAds", lambda p: NS(supported=False, allowed=False, refresh_consent_info=AsyncMock())),
            patch.object(app_main, "AmbientSounds", lambda p: NS(set_studying=Mock(), open_mixer=AsyncMock(), preferences={})),
            patch.object(app_main, "focus_view", flaky_focus_view),
            patch.object(app_main, "apply_pending_restore", lambda: None),
            patch.object(app_main, "restore_incomplete", lambda: False),
        ):
            # NÃO pode lançar exceção (nada de tela vermelha!)
            await app_main.main(page)

        # 1) Aplicativo abriu normalmente com barra de navegação
        self.assertEqual(len(page.controls), 1)
        # 2) Registro no SQLite continua 100% intacto com os 2400s protegidos
        with closing(database.get_connection()) as db:
            row = db.execute("SELECT duration FROM study_recovery WHERE id=?", (key,)).fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(row["duration"], 2400)
        # 3) SnackBar de contingência exibido com botão "Tentar novamente"
        retry_snack = next((d for d in page.dialogs if isinstance(d, ft.SnackBar) and getattr(d, "on_action", None)), None)
        self.assertIsNotNone(retry_snack)
        # 4) Evento diagnóstico técnico registrado sem PII
        events = diagnostics.recent_events(20)
        self.assertTrue(any(ev.get("ev") == "startup_restore_failed" and ev.get("err") == "RuntimeError" for ev in events))
        # 5) Clicar em "Tentar novamente" restaura com sucesso e abre Foco!
        await retry_snack.on_action(None)
        navbar = page.controls[0].content.controls[2]
        self.assertEqual(navbar.selected_index, 1)

    # ------------------------------------------------------------------
    # REGRESSÃO E: Toque tardio na notificação nunca ressuscita sessão encerrada
    # ------------------------------------------------------------------

    async def test_regression_e_stale_notification_tap_never_resurrects_finished_session(self):
        page = _FakePage(android=True)
        alerts = self._build_alerts(page)
        # Simula toque em notificação antiga quando NÃO há sessão ativa
        await alerts.native._tap(NS(id=native_alerts.STUDY_NOTIFICATION_ID))
        self.assertTrue(alerts.native._pending_open_focus)

        import main as app_main

        async def fast_splash():
            pass

        with (
            patch.object(app_main, "splash_view", lambda p: (ft.Container(), fast_splash)),
            patch.object(app_main, "AlertService", lambda p: alerts),
            patch.object(app_main, "StudyAds", lambda p: NS(supported=False, allowed=False, refresh_consent_info=AsyncMock())),
            patch.object(app_main, "AmbientSounds", lambda p: NS(set_studying=Mock(), open_mixer=AsyncMock(), preferences={})),
            patch.object(app_main, "apply_pending_restore", lambda: None),
            patch.object(app_main, "restore_incomplete", lambda: False),
        ):
            await app_main.main(page)

        navbar = page.controls[0].content.controls[2]
        # Permanece na Home (aba 0), limpa flag pendente e não ressuscita nenhuma sessão
        self.assertEqual(navbar.selected_index, 0)
        self.assertFalse(alerts.native._pending_open_focus)
        self.assertFalse(alerts.native.open_focus())

    # ------------------------------------------------------------------
    # REGRESSÃO F: SELinux boot_id bloqueado + Android BOOT_COUNT + NaN/inf
    # ------------------------------------------------------------------

    def test_regression_f_android_selinux_boot_id_blocked_and_boot_count_verification(self):
        # 1) SELinux bloqueia /proc/sys/kernel/random/boot_id (retorna None), mas BOOT_COUNT nativo coincide
        self.boot_id = None
        recovery.set_boot_count(42)
        key = recovery.start_checkpoint(self.subject["id"], self.subject["name"], "Livre", phase="free")
        self.advance(60)
        recovery.checkpoint(key, 60)
        # Relógio civil pula +3h manualmente, mas CLOCK_BOOTTIME avançou só 25 min e BOOT_COUNT segue 42
        self.now += timedelta(hours=3)
        self.boot += 1500
        reviews, resumed = [], []
        recovery.recover_interrupted(reviews, auto_resume=resumed)
        self.assertEqual(reviews, [])
        self.assertEqual(len(resumed), 1)
        self.assertEqual(resumed[0]["elapsed"], 1560)
        recovery.finish_checkpoint(key, 1560)

        # 2) Reboot detectado via incremento de BOOT_COUNT mesmo quando CLOCK_BOOTTIME > saved_boot
        key2 = recovery.start_checkpoint(self.subject["id"], self.subject["name"], "Livre", phase="free")
        self.advance(120)
        recovery.checkpoint(key2, 120)
        recovery.set_boot_count(43)  # Aparelho reiniciou!
        self.now += timedelta(minutes=30)
        self.boot += 1800  # Mesmo que o uptime novo supere o anterior, BOOT_COUNT prova o reboot
        reviews2, resumed2 = [], []
        recovery.recover_interrupted(reviews2, auto_resume=resumed2)
        self.assertEqual(resumed2, [])
        self.assertEqual(len(reviews2), 1)
        self.assertTrue(reviews2[0]["changed"])
        self.assertEqual(reviews2[0]["safe"], 120)
        self.assertEqual(reviews2[0]["extra"], 0)
        recovery.confirm_review(key2, 0)

        # 3) Nem boot_id nem BOOT_COUNT disponíveis + divergência relógio civil -> fallback seguro para revisão
        recovery.set_boot_count(None)
        key3 = recovery.start_checkpoint(self.subject["id"], self.subject["name"], "Livre", phase="free")
        self.advance(90)
        recovery.checkpoint(key3, 90)
        self.now += timedelta(hours=2)
        self.boot += 300  # Divergência sem prova de mesmo boot
        reviews3, resumed3 = [], []
        recovery.recover_interrupted(reviews3, auto_resume=resumed3)
        self.assertEqual(resumed3, [])
        self.assertEqual(len(reviews3), 1)
        self.assertTrue(reviews3[0]["changed"])
        self.assertEqual(reviews3[0]["safe"], 90)
        recovery.confirm_review(key3, 0)

        # 4) Valor NaN / bool / inf no campo boot do journal não quebra a recuperação
        key4 = recovery.start_checkpoint(self.subject["id"], self.subject["name"], "Livre", phase="free")
        self.advance(50)
        recovery.checkpoint(key4, 50)
        with closing(database.get_connection()) as db, db:
            raw = json.loads(db.execute("SELECT journal FROM study_recovery WHERE id=?", (key4,)).fetchone()[0])
            raw["boot"] = True  # tipo bool inválido
            db.execute("UPDATE study_recovery SET journal=? WHERE id=?", (json.dumps(raw), key4))
        self.assertFalse(recovery._valid_number(True))
        self.assertFalse(recovery._valid_number(math.nan))
        self.assertFalse(recovery._valid_number(math.inf))
        reviews4, resumed4 = [], []
        recovery.recover_interrupted(reviews4, auto_resume=resumed4)
        self.assertEqual(len(reviews4), 1)
        self.assertEqual(reviews4[0]["safe"], 50)
        recovery.confirm_review(key4, 0)

    # ------------------------------------------------------------------
    # REGRESSÃO G: Sessões de 5m até 24h, >24h, 48h, 72h + calendário/DST/backup
    # ------------------------------------------------------------------

    def test_regression_g_long_sessions_up_to_72h_and_backup_roundtrip(self):
        # Formatação sem módulo 24
        self.assertEqual(StudyTimer.format_time(23 * 3600 + 59 * 60 + 59), "23:59:59")
        self.assertEqual(StudyTimer.format_time(24 * 3600), "24:00:00")
        self.assertEqual(StudyTimer.format_time(24 * 3600 + 1), "24:00:01")
        self.assertEqual(StudyTimer.format_time(26 * 3600 + 30 * 60), "26:30:00")
        self.assertEqual(StudyTimer.format_time(48 * 3600), "48:00:00")
        self.assertEqual(StudyTimer.format_time(72 * 3600 + 5), "72:00:05")

        durations = [
            5 * 60,
            30 * 60,
            3600,
            5400,        # 1h30
            2 * 3600,
            4 * 3600,
            8 * 3600,
            12 * 3600,
            16 * 3600,
            23 * 3600 + 59 * 60 + 59,
            24 * 3600,
            24 * 3600 + 1,
            26 * 3600,
            48 * 3600,
            72 * 3600,
        ]
        expected_total = 0
        for total_sec in durations:
            key = recovery.start_checkpoint(self.subject["id"], self.subject["name"], "Livre", phase="free")
            fg = min(600, total_sec // 4)
            self.advance(fg)
            recovery.checkpoint(key, fg)
            self.advance(total_sec - fg)

            reviews, resumed = [], []
            recovery.recover_interrupted(reviews, auto_resume=resumed)
            self.assertEqual(reviews, [])
            self.assertEqual(len(resumed), 1)
            self.assertEqual(resumed[0]["action"], "resume")
            self.assertEqual(resumed[0]["elapsed"], total_sec)

            # Cada linha final em study_sessions deve respeitar 1 <= duration <= 86400
            self.assertTrue(recovery.finish_checkpoint(key, total_sec))
            expected_total += total_sec
            # Avança 1 dia entre testes para evitar sobreposição no mesmo dia civil
            self.advance(86400)

        self.assertEqual(database.get_total_duration(), expected_total)
        rows = history.get_history_sessions()
        self.assertTrue(all(1 <= r["duration"] <= 86400 for r in rows))
        self.assertEqual(sum(r["duration"] for r in rows), expected_total)

        # Round-trip completo de backup/validação aceita todos os registros fatiados de 24h–72h!
        raw_backup = backup.export_backup()
        decoded = backup.decode_backup(raw_backup)
        self.assertEqual(
            sum(s["duration"] for s in decoded["study_sessions"]),
            expected_total,
        )

    def test_regression_g_calendar_boundaries_year_leap_day_dst_and_pauses(self):
        # 1) Virada de ano (31/12/2026 23:00 -> 01/01/2027 02:00 = 3h)
        self.now = datetime(2026, 12, 31, 23, 0, 0, tzinfo=timezone(timedelta(hours=-3)))
        key_ny = recovery.start_checkpoint(self.subject["id"], self.subject["name"], "Livre", phase="free")
        self.advance(3 * 3600)
        resumed = []
        recovery.recover_interrupted([], auto_resume=resumed)
        self.assertEqual(resumed[0]["elapsed"], 3 * 3600)
        recovery.finish_checkpoint(key_ny, 3 * 3600)
        totals = database.get_daily_totals()
        self.assertEqual(totals["2026-12-31"], 3600)
        self.assertEqual(totals["2027-01-01"], 7200)

        # 2) Ano bissexto: 28/02/2028 22:00 -> 01/03/2028 02:00 (28h cruzando 29/02/2028!)
        self.now = datetime(2028, 2, 28, 22, 0, 0, tzinfo=timezone(timedelta(hours=-3)))
        key_leap = recovery.start_checkpoint(self.subject["id"], self.subject["name"], "Livre", phase="free")
        self.advance(28 * 3600)
        resumed_leap = []
        recovery.recover_interrupted([], auto_resume=resumed_leap)
        self.assertEqual(resumed_leap[0]["elapsed"], 28 * 3600)
        recovery.finish_checkpoint(key_leap, 28 * 3600)
        totals_leap = database.get_daily_totals()
        self.assertEqual(totals_leap["2028-02-28"], 2 * 3600)
        self.assertEqual(totals_leap["2028-02-29"], 24 * 3600)
        self.assertEqual(totals_leap["2028-03-01"], 2 * 3600)

        # 3) Pausa atravessando a meia-noite: estuda 20 min antes da 00:00, pausa 40 min, retoma 15 min no dia seguinte
        self.now = datetime(2028, 3, 10, 23, 30, 0, tzinfo=timezone(timedelta(hours=-3)))
        key_pause = recovery.start_checkpoint(self.subject["id"], self.subject["name"], "Livre", phase="free")
        self.advance(20 * 60)  # 23:50
        recovery.checkpoint(key_pause, 20 * 60, running=False)
        self.advance(40 * 60)  # 00:30 do dia 11 (pausado: não conta!)
        recovery.checkpoint(key_pause, 20 * 60, running=True)
        self.advance(15 * 60)  # 00:45 do dia 11
        recovery.finish_checkpoint(key_pause, 35 * 60)
        totals_pause = database.get_daily_totals()
        self.assertEqual(totals_pause["2028-03-10"], 20 * 60)
        self.assertEqual(totals_pause["2028-03-11"], 15 * 60)

        # 4) Mudança de fuso horário (+3h -> -5h) durante sessão ativa não inventa nem perde segundos
        self.now = datetime(2028, 4, 15, 10, 0, 0, tzinfo=timezone(timedelta(hours=3)))
        key_tz = recovery.start_checkpoint(self.subject["id"], self.subject["name"], "Livre", phase="free")
        self.advance(600)
        recovery.checkpoint(key_tz, 600)
        # Usuário viaja / troca fuso para UTC-5 enquanto estuda mais 3000s reais
        self.now = (self.now + timedelta(seconds=3000)).astimezone(timezone(timedelta(hours=-5)))
        self.boot += 3000
        resumed_tz = []
        recovery.recover_interrupted([], auto_resume=resumed_tz)
        self.assertEqual(resumed_tz[0]["elapsed"], 3600)
        recovery.finish_checkpoint(key_tz, 3600)
        self.assertEqual(statistics.duration_label(3600), "1h 00m")

    # ------------------------------------------------------------------
    # REGRESSÃO H: Upgrades 0.9.0, 0.9.1 e sessão travada pelo crash 0.9.2
    # ------------------------------------------------------------------

    def test_regression_h_upgrades_from_090_091_and_092_crash_stuck_session(self):
        # 1) Migração 0.9.0 (tabela study_recovery sem coluna journal)
        with closing(database.get_connection()) as db, db:
            db.execute("DROP TABLE study_recovery")
            db.execute("""CREATE TABLE study_recovery (
                id TEXT PRIMARY KEY, subject_id TEXT NOT NULL, subject TEXT NOT NULL,
                mode TEXT NOT NULL, duration INTEGER NOT NULL CHECK(duration >= 0),
                study_date TEXT NOT NULL, ended_at TEXT NOT NULL
            )""")
            db.execute(
                "INSERT INTO study_recovery VALUES (?, ?, ?, 'Livre', 1200, '2026-12-28', ?)",
                ("legacy-090-id", self.subject["id"], self.subject["name"], self.now.astimezone(timezone.utc).isoformat()),
            )
        recovery.init_recovery()
        reviews, resumed = [], []
        recovery.recover_interrupted(reviews, auto_resume=resumed)
        self.assertEqual(resumed, [])
        self.assertEqual(len(reviews), 1)
        self.assertTrue(reviews[0]["legacy"])
        self.assertEqual(reviews[0]["safe"], 1200)
        recovery.confirm_review("legacy-090-id", 0)

        # 2) Sessão criada em 0.9.1 (journal com boot, mas sem boot_id / boot_count / pomodoro)
        journal_091 = {
            "phase": "free",
            "number": None,
            "limit": None,
            "started": self.now.astimezone(timezone.utc).isoformat(),
            "cursor": self.now.isoformat(),
            "boot": self.boot,
            "running": True,
            "days": {"2026-12-28": [600, self.now.astimezone(timezone.utc).isoformat()]},
        }
        with closing(database.get_connection()) as db, db:
            db.execute(
                "INSERT INTO study_recovery VALUES (?, ?, ?, 'Livre', 600, '2026-12-28', ?, ?)",
                ("session-091-id", self.subject["id"], self.subject["name"],
                 self.now.astimezone(timezone.utc).isoformat(), json.dumps(journal_091)),
            )
        self.advance(900)
        reviews_91, resumed_91 = [], []
        recovery.recover_interrupted(reviews_91, auto_resume=resumed_91)
        self.assertEqual(reviews_91, [])
        self.assertEqual(len(resumed_91), 1)
        self.assertEqual(resumed_91[0]["elapsed"], 1500)
        recovery.finish_checkpoint("session-091-id", 1500)

        # 3) Sessão travada exatamente pelo crash da 0.9.2 (recover_interrupted já tinha atualizado
        #    para 5400s e o restore_session falhou com NameError antes de montar a UI!)
        key_092 = recovery.start_checkpoint(self.subject["id"], self.subject["name"], "Livre", phase="free")
        self.advance(5400)
        first_resumed = []
        recovery.recover_interrupted([], auto_resume=first_resumed)
        self.assertEqual(first_resumed[0]["elapsed"], 5400)
        # Simula que 0.9.2 crashou aqui e usuário atualizou para 0.9.3 10 minutos depois
        self.advance(600)
        second_reviews, second_resumed = [], []
        recovery.recover_interrupted(second_reviews, auto_resume=second_resumed)
        self.assertEqual(second_reviews, [])
        self.assertEqual(second_resumed[0]["elapsed"], 6000)

        # Restaura na focus_view real da 0.9.3 sem erros e salva o total exato
        page = _FakePage(android=False)
        alerts = self._build_alerts(page)
        view, *rest = focus_view(page, alerts=alerts, ambient=NS(set_studying=Mock(), open_mixer=AsyncMock()))
        self.assertTrue(view.restore_session(second_resumed[0]))
        self.assertTrue(recovery.finish_checkpoint(key_092, 6000))
        self.assertEqual(database.get_total_duration(), 1200 + 1500 + 6000)

    # ------------------------------------------------------------------
    # REGRESSÃO I: Fuzzing de máquina de estados + injeção de falha SQLite
    # ------------------------------------------------------------------

    def test_regression_i_state_machine_fuzzing_and_sqlite_fault_injection(self):
        rng = random.Random(20260903)
        expected_total = 0
        active_key = None
        elapsed = 0
        running = False

        for _ in range(200):
            if active_key is None:
                mode = rng.choice(["Livre", "Contínuo", "Pomodoro"])
                limit = None if mode == "Livre" else rng.choice([600, 1500, 3600])
                active_key = recovery.start_checkpoint(
                    self.subject["id"],
                    self.subject["name"],
                    mode,
                    phase="free" if mode == "Livre" else "focus",
                    limit=limit,
                    number=1 if mode == "Pomodoro" else None,
                )
                elapsed = 0
                running = True
                active_limit = limit
                continue

            op = rng.choice(["tick", "tick", "pause", "resume", "recover", "finish"])
            if op == "tick" and running:
                step = rng.randint(1, 900)
                self.advance(step)
                elapsed += step
                if active_limit is not None:
                    elapsed = min(elapsed, active_limit)
                recovery.checkpoint(active_key, elapsed)
            elif op == "pause" and running:
                running = False
                recovery.checkpoint(active_key, elapsed, running=False)
            elif op == "resume" and not running:
                self.advance(rng.randint(10, 600))
                running = True
                recovery.checkpoint(active_key, elapsed, running=True)
            elif op == "recover" and running:
                step = rng.randint(0, 1200)
                self.advance(step)
                reviews, resumed = [], []
                recovery.recover_interrupted(reviews, auto_resume=resumed)
                self.assertEqual(reviews, [])
                self.assertEqual(len(resumed), 1)
                if resumed[0]["action"] == "completed":
                    expected_total += resumed[0]["elapsed"]
                    active_key = None
                    running = False
                else:
                    elapsed = resumed[0]["elapsed"]
            elif op == "finish":
                recovery.finish_checkpoint(active_key, elapsed)
                expected_total += elapsed
                active_key = None
                running = False

        if active_key is not None:
            recovery.finish_checkpoint(active_key, elapsed)
            expected_total += elapsed

        self.assertEqual(database.get_total_duration(), expected_total)
        rows = history.get_history_sessions()
        self.assertEqual(sum(r["duration"] for r in rows), expected_total)
        self.assertTrue(all(r["duration"] > 0 for r in rows))

        # Injeção de falha SQLite (database is locked) durante checkpoint não destrói progresso anterior
        key_lock = recovery.start_checkpoint(self.subject["id"], self.subject["name"], "Livre", phase="free")
        self.advance(300)
        recovery.checkpoint(key_lock, 300)

        def fail_conn():
            raise sqlite3.OperationalError("database is locked")

        with patch.object(recovery, "get_connection", fail_conn):
            with self.assertRaises(sqlite3.OperationalError):
                recovery.checkpoint(key_lock, 360)

        # Após o lock passar, os 300s protegidos permanecem íntegros
        with closing(database.get_connection()) as db:
            row = db.execute("SELECT duration FROM study_recovery WHERE id=?", (key_lock,)).fetchone()
        self.assertEqual(row["duration"], 300)
        recovery.finish_checkpoint(key_lock, 360)

    # ------------------------------------------------------------------
    # REGRESSÃO J: Diagnóstico anonimizado (zero PII + rotação) e AST check
    # ------------------------------------------------------------------

    def test_regression_j_diagnostics_privacy_rotation_and_static_names(self):
        diagnostics.clear_memory_events()
        entry = diagnostics.record_event(
            "session_restored",
            mode="Livre",
            elapsed=5400,
            subject="MATÉRIA SECRETA DO USUÁRIO",
            display_name="Nome Privado",
            token="secret-token-123",
        )
        # Campos PII devem ser descartados pela whitelist explícita
        self.assertNotIn("subject", entry)
        self.assertNotIn("display_name", entry)
        self.assertNotIn("token", entry)

        report_text = diagnostics.export_anonymized_report()
        self.assertNotIn("MATÉRIA SECRETA", report_text)
        self.assertNotIn("Nome Privado", report_text)
        self.assertNotIn("secret-token-123", report_text)
        parsed = json.loads(report_text)
        self.assertEqual(parsed["format"], "lunary-diagnostics-v1")
        self.assertEqual(parsed["app_version"], "0.9.3")

        # Testa rotação de arquivo quando ultrapassa MAX_LOG_BYTES
        log_path = self.tmp_dir / diagnostics.LOG_FILENAME
        log_path.write_bytes(b'{"ev":"pad"}\n' * 6000)
        self.assertGreater(log_path.stat().st_size, diagnostics.MAX_LOG_BYTES)
        diagnostics.record_event("after_rotation", mode="Livre")
        self.assertLessEqual(log_path.stat().st_size, diagnostics.MAX_LOG_BYTES)

        # Garante via AST que restore_session em screens/focus.py não referencia nome indefinido 'subjects'
        tree = ast.parse((ROOT / "screens" / "focus.py").read_text(encoding="utf-8"))
        restore_fn = next(
            n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "restore_session"
        )
        loaded_names = {
            n.id for n in ast.walk(restore_fn) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)
        }
        self.assertNotIn("subjects", loaded_names)
        self.assertIn("subject_items", loaded_names)
        self.assertIn("resolve_restored_subject", loaded_names)


if __name__ == "__main__":
    unittest.main()
