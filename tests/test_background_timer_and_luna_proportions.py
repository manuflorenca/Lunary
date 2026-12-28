"""Testes de regressão para temporização durável em segundo plano, recuperação automática,
janela excepcional responsiva e padronização de proporções da Luna."""

import asyncio
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace as NS
import unittest
from unittest.mock import Mock, patch

import flet as ft
from PIL import Image

from main import parse_recovery_duration, review_interruption
from services import database, history, recovery, settings, statistics, subjects
from services.luna_accessories import WEARABLE_IDS
from services.timer import StudyTimer

ROOT = Path(__file__).resolve().parents[1]


class BackgroundTimerAndRecoveryTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.now = datetime(2026, 12, 28, 11, 25, 59, tzinfo=timezone(timedelta(hours=-3)))
        self.boot = 5000.0
        self.boot_id = "boot-uuid-aaaa-1111"
        for stub in (
            patch.object(database, "DB_PATH", Path(tmp.name) / "lunary.db"),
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
        history.ensure_history_schema()
        recovery.init_recovery()
        self.subject = subjects.list_subjects()[0]

    def advance(self, seconds):
        self.now += timedelta(seconds=seconds)
        self.boot += seconds

    def test_reproduction_original_one_hour_free_mode_auto_resumes_without_modal(self):
        """Reproduz o caso real relatado: 04:17 em primeiro plano + 01:10:12 em segundo plano com morte do processo."""
        key = recovery.start_checkpoint(self.subject["id"], self.subject["name"], "Livre", phase="free")
        # 4m17s (257s) em primeiro plano até 11:30:16
        self.advance(257)
        recovery.checkpoint(key, 257)

        # Processo Android encerrado pelo sistema enquanto tela fica bloqueada por 01:10:12 (4212s)
        self.advance(4212)

        reviews = []
        resumed = []
        recovered_count = recovery.recover_interrupted(reviews, auto_resume=resumed)

        # Nenhuma janela manual deve aparecer! Sessão deve retomar ativa em 01:14:29 (4469s)
        self.assertEqual(reviews, [])
        self.assertEqual(recovered_count, 0)
        self.assertEqual(len(resumed), 1)
        item = resumed[0]
        self.assertEqual(item["action"], "resume")
        self.assertEqual(item["id"], key)
        self.assertEqual(item["mode"], "Livre")
        self.assertEqual(item["elapsed"], 257 + 4212)

        # Usuário estuda mais 31s e encerra manualmente -> histórico recebe total exato 4500s (1h15m) sem duplicação
        self.advance(31)
        self.assertTrue(recovery.finish_checkpoint(key, 4500))
        self.assertTrue(recovery.finish_checkpoint(key, 4500))  # idempotente
        rows = history.get_history_sessions()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["duration"], 4500)
        self.assertEqual(database.get_total_duration(), 4500)

    def test_long_durations_5m_to_8h_simulated_clocks_livre(self):
        """Valida sessões de 5 min, 15 min, 30 min, 1h, 2h, 4h e 8h com suspensão e morte de processo."""
        durations = [5 * 60, 15 * 60, 30 * 60, 3600, 2 * 3600, 4 * 3600, 8 * 3600]
        expected_total = 0
        for total_sec in durations:
            key = recovery.start_checkpoint(self.subject["id"], self.subject["name"], "Livre", phase="free")
            fg = min(120, total_sec // 3)
            self.advance(fg)
            recovery.checkpoint(key, fg)
            self.advance(total_sec - fg)

            reviews, resumed = [], []
            recovery.recover_interrupted(reviews, auto_resume=resumed)
            self.assertEqual(reviews, [])
            self.assertEqual(len(resumed), 1)
            self.assertEqual(resumed[0]["action"], "resume")
            self.assertEqual(resumed[0]["elapsed"], total_sec)

            recovery.finish_checkpoint(key, total_sec)
            expected_total += total_sec

        self.assertEqual(database.get_total_duration(), expected_total)
        # 5m+15m+30m+1h+2h+4h+8h a partir das 11:25:59 atravessa a meia-noite na sessão de 8h -> 8 registros diários exatos
        self.assertEqual(len(history.get_history_sessions()), len(durations) + 1)

    def test_continuous_60min_returning_after_75min_caps_strictly_at_60min(self):
        key = recovery.start_checkpoint(
            self.subject["id"], self.subject["name"], "Contínuo", phase="focus", limit=3600
        )
        self.advance(300)
        recovery.checkpoint(key, 300)
        # Retorna 75 min depois do início (+70 min após o checkpoint)
        self.advance(70 * 60)

        reviews, resumed = [], []
        recovered = recovery.recover_interrupted(reviews, auto_resume=resumed)
        self.assertEqual(reviews, [])
        self.assertEqual(recovered, 1)
        self.assertEqual(len(resumed), 1)
        self.assertEqual(resumed[0]["action"], "completed")
        self.assertEqual(resumed[0]["elapsed"], 3600)

        rows = history.get_history_sessions()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["duration"], 3600)
        self.assertEqual(rows[0]["completed"], 1)

    def test_pomodoro_mid_focus_auto_resumes_with_cycle_state_and_past_limit_completes_once(self):
        pomo = dict(focus=25, short=5, long=15, cycles=4, index=2, all_completed=True)
        key = recovery.start_checkpoint(
            self.subject["id"], self.subject["name"], "Pomodoro",
            phase="focus", limit=1500, number=2, pomodoro=pomo,
        )
        self.advance(180)
        recovery.checkpoint(key, 180)
        self.advance(600)  # total 780s (13m) de 25m -> ainda em andamento

        reviews, resumed = [], []
        recovery.recover_interrupted(reviews, auto_resume=resumed)
        self.assertEqual(reviews, [])
        self.assertEqual(len(resumed), 1)
        self.assertEqual(resumed[0]["action"], "resume")
        self.assertEqual(resumed[0]["elapsed"], 780)
        self.assertEqual(resumed[0]["number"], 2)
        self.assertEqual(resumed[0]["pomodoro"]["index"], 2)

        # Agora passa do limite (mais 20 min) -> finaliza apenas Foco 2 em 1500s sem inventar Foco 3
        self.advance(1200)
        reviews2, resumed2 = [], []
        recovered = recovery.recover_interrupted(reviews2, auto_resume=resumed2)
        self.assertEqual(reviews2, [])
        self.assertEqual(recovered, 1)
        self.assertEqual(resumed2[0]["action"], "completed")
        self.assertEqual(resumed2[0]["elapsed"], 1500)
        self.assertEqual(database.get_total_duration(), 1500)

    def test_manual_clock_tampering_uses_monotonic_boottime_and_reboot_falls_back_to_review(self):
        # 1) Relógio civil adiantado manualmente em +5h, mas CLOCK_BOOTTIME avançou só 20 min
        key = recovery.start_checkpoint(self.subject["id"], self.subject["name"], "Livre", phase="free")
        self.advance(60)
        recovery.checkpoint(key, 60)
        self.now += timedelta(hours=5)
        self.boot += 1200  # 20 min reais
        reviews, resumed = [], []
        recovery.recover_interrupted(reviews, auto_resume=resumed)
        self.assertEqual(reviews, [])
        self.assertEqual(resumed[0]["action"], "resume")
        self.assertEqual(resumed[0]["elapsed"], 1260)  # 60 + 1200, NUNCA 5h!
        recovery.finish_checkpoint(key, 1260)

        # 2) Reinicialização real (boot_id muda) -> vai para janela excepcional sem inventar horas
        key2 = recovery.start_checkpoint(self.subject["id"], self.subject["name"], "Livre", phase="free")
        self.advance(95)
        recovery.checkpoint(key2, 95)
        self.now += timedelta(hours=2)
        self.boot = 120.0
        self.boot_id = "boot-uuid-bbbb-2222"
        reviews2, resumed2 = [], []
        recovery.recover_interrupted(reviews2, auto_resume=resumed2)
        self.assertEqual(resumed2, [])
        self.assertEqual(len(reviews2), 1)
        self.assertTrue(reviews2[0]["changed"])
        self.assertEqual(reviews2[0]["safe"], 95)
        self.assertEqual(reviews2[0]["extra"], 0)
        recovery.confirm_review(key2, 0)
        self.assertEqual(database.get_total_duration(), 1260 + 95)

    def test_midnight_crossing_during_background_splits_across_two_days(self):
        self.now = datetime(2026, 12, 28, 23, 30, 0, tzinfo=timezone(timedelta(hours=-3)))
        key = recovery.start_checkpoint(self.subject["id"], self.subject["name"], "Livre", phase="free")
        self.advance(300)  # 23:35
        recovery.checkpoint(key, 300)
        self.advance(3600)  # 00:35 do dia 29 (30 min no dia 28 + 35 min no dia 29 = 65 min total)

        reviews, resumed = [], []
        recovery.recover_interrupted(reviews, auto_resume=resumed)
        self.assertEqual(reviews, [])
        self.assertEqual(resumed[0]["elapsed"], 3900)
        recovery.finish_checkpoint(key, 3900)

        totals = database.get_daily_totals()
        self.assertEqual(totals["2026-12-28"], 1800)
        self.assertEqual(totals["2026-12-29"], 2100)
        self.assertEqual(database.get_total_duration(), 3900)

    async def test_exceptional_dialog_validation_and_continue_studying(self):
        # Validador rejeita lixo, negativos, minutos/segundos >= 60 e acima do máximo
        with self.assertRaises(ValueError):
            parse_recovery_duration("292929", "00", "00", 3600)
        with self.assertRaises(ValueError):
            parse_recovery_duration("00", "60", "00", 3600)
        with self.assertRaises(ValueError):
            parse_recovery_duration("00", "00", "99", 3600)
        with self.assertRaises(ValueError):
            parse_recovery_duration("-1", "00", "00", 3600)
        with self.assertRaises(ValueError):
            parse_recovery_duration("abc", "00", "00", 3600)
        self.assertEqual(parse_recovery_duration("01", "10", "12", 4212), 4212)

        # Fluxo "Continuar estudando" a partir da janela excepcional
        key = recovery.start_checkpoint(self.subject["id"], self.subject["name"], "Livre", phase="free")
        self.advance(120)
        recovery.checkpoint(key, 120)
        self.advance(600)
        items = []
        recovery.recover_interrupted(items)  # gera item excepcional com extra=600
        item = items[0]

        page = NS(show_dialog=Mock(), pop_dialog=Mock(), update=Mock(), theme_mode=ft.ThemeMode.LIGHT)
        task = asyncio.create_task(review_interruption(page, item, allow_continue=True))
        await asyncio.sleep(0)
        dialog = page.show_dialog.call_args.args[0]
        self.assertEqual(dialog.hours_field.keyboard_type, ft.KeyboardType.NUMBER)
        dialog.minutes_field.value = "05"  # 300s adicionais válidos
        # Botão "Continuar estudando" (índice 1: [Salvar só tempo salvo, Continuar estudando, Confirmar e salvar])
        await dialog.actions[1].on_click(None)
        resumed = await task
        self.assertEqual(resumed["action"], "resume")
        self.assertEqual(resumed["elapsed"], 420)  # 120 + 300


class LunaProportionsConsistencyTests(unittest.TestCase):
    def test_all_accessories_preserve_body_proportions_without_clipping(self):
        assets = ROOT / "assets"
        animations = [
            "luna_idle.webp",
            "luna_studying_animated.webp",
            "luna_sleeping_animated.webp",
            "luna_celebrating_animated.webp",
            "luna_triste_animated.webp",
            "luna_carente_animated.webp",
            "luna_esperancosa_animated.webp",
            "luna_bravinha_animated.webp",
            "luna_front.png",
        ]

        def body_width(path):
            with Image.open(path) as im:
                im.seek(0)
                fr = im.convert("RGBA")
                w, h = fr.size
                px = fr.load()
                xs = [x for y in range(int(h * 0.68), h) for x in range(w) if px[x, y][3] > 200]
                return (max(xs) - min(xs)) / w

        for anim in animations:
            base_w = body_width(assets / "luna" / anim)
            for key in sorted(WEARABLE_IDS):
                p = assets / "accessories" / key / anim
                ratio = body_width(p) / base_w
                self.assertGreaterEqual(
                    ratio, 0.85,
                    f"{p.relative_to(ROOT)} encolheu demais ({ratio:.1%})",
                )
                self.assertLessEqual(ratio, 1.05, f"{p.relative_to(ROOT)} aumentou demais ({ratio:.1%})")
                with Image.open(p) as im:
                    w, h = im.size
                    for idx in range(getattr(im, "n_frames", 1)):
                        im.seek(idx)
                        bb = im.convert("RGBA").getbbox()
                        self.assertIsNotNone(bb)
                        self.assertGreaterEqual(bb[0], 0)
                        self.assertGreaterEqual(bb[1], 0)
                        self.assertLessEqual(bb[2], w)
                        self.assertLessEqual(bb[3], h)
