import io
import json
import os
from unittest import TestCase
from unittest.mock import Mock, patch
from uuid import uuid4

from approval import core
from approval.db import Issue


SETTINGS = {
    "CORE_SUPABASE_URL": "https://core.example.invalid/",
    "CORE_PUBLISHABLE_KEY": "sb_publishable_test",
    "CORE_LOOKUP_KEY": "sb_secret_test",
}


class CoreReadiness(TestCase):
    def test_check_uses_the_correct_keys_and_requests_no_student_data(self):
        opener = Mock()
        opener.open.side_effect = [io.BytesIO(b'{"version":"test"}'), io.BytesIO(b"null")]
        with patch.dict(os.environ, SETTINGS, clear=True), patch.object(core.urllib.request, "build_opener", return_value=opener):
            core.check()

        auth, lookup = (call.args[0] for call in opener.open.call_args_list)
        self.assertEqual(auth.full_url, SETTINGS["CORE_SUPABASE_URL"] + "auth/v1/health")
        self.assertEqual(auth.get_method(), "GET")
        self.assertEqual(auth.get_header("Apikey"), SETTINGS["CORE_PUBLISHABLE_KEY"])
        self.assertIsNone(auth.get_header("Authorization"))
        self.assertEqual(lookup.full_url, SETTINGS["CORE_SUPABASE_URL"] + "rest/v1/rpc/approval_lookup_student")
        self.assertEqual(lookup.get_method(), "POST")
        self.assertEqual(lookup.get_header("Apikey"), SETTINGS["CORE_LOOKUP_KEY"])
        self.assertEqual(json.loads(lookup.data), {"p_student_no": None})

    def test_missing_keys_and_invalid_origin_do_not_send_a_request(self):
        with patch.object(core.urllib.request, "build_opener") as opener:
            with patch.dict(os.environ, {}, clear=True), self.assertRaisesRegex(Issue, "CORE_PUBLISHABLE_KEY"):
                core.check()
            settings = {**SETTINGS, "CORE_SUPABASE_URL": "https://wrong.example/path"}
            with patch.dict(os.environ, settings, clear=True), self.assertRaisesRegex(Issue, "인증 서버 접근 실패"):
                core.check()
            opener.assert_not_called()

    def test_unexpected_response_fails_with_no_response_details(self):
        with patch.dict(os.environ, SETTINGS, clear=True), patch.object(
            core, "_request", side_effect=[{"version": "test"}, {"sensitive": "fixture"}]
        ), self.assertRaisesRegex(Issue, "학번 없는 요청에 값을 반환") as caught:
            core.check()
        self.assertNotIn("fixture", str(caught.exception))

    def test_roster_distinguishes_no_match_from_bad_data(self):
        profile = dict(student_no="2601", core_student_id=str(uuid4()), name="Fictional Student",
                       class_label="G9", grade=9, section="")
        with patch.object(core, "post", return_value=None) as post:
            self.assertIsNone(core.roster("2601"))
            post.assert_called_once_with("/rest/v1/rpc/approval_lookup_student",
                                         {"p_student_no": "2601"}, service=True)
            post.return_value = profile
            self.assertEqual(core.roster("2601"), (profile["core_student_id"], profile["name"], "G9", 9, ""))
            invalid = [[], {}, "unexpected", dict(profile, student_no="2602"),
                       dict(profile, core_student_id="invalid"), dict(profile, name=" "),
                       dict(profile, name=["unexpected"]), dict(profile, class_label=None),
                       dict(profile, grade=True), dict(profile, grade={}), dict(profile, grade=13),
                       dict(profile, section=[])]
            for index, bad in enumerate(invalid):
                with self.subTest(case=index):
                    post.return_value = bad
                    with self.assertRaises(Issue) as caught:
                        core.roster("2601")
                    self.assertEqual(caught.exception.status, 503)
                    self.assertNotIn(profile["name"], str(caught.exception))
                    self.assertNotIn("2601", str(caught.exception))
