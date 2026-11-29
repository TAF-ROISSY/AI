import io
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import Mock

from jarvis.server.icloud_calendar import ICloudCalendar
from jarvis.server.owner import Owner

OWNER = {"iss": "issuer", "sub": "me"}
COLLECTION = "https://p01-caldav.icloud.com/user/calendars/work/"
NOW = datetime(2026, 11, 29, 9, tzinfo=timezone.utc)


class Response(io.BytesIO):
    status = 207


class ICloudCalendarTest(unittest.TestCase):
    def test_rejects_external_host_and_non_owner_before_reading_credentials(self):
        credentials, network = Mock(), Mock()
        owner = Owner("issuer", "me")
        with self.assertRaises(ValueError):
            ICloudCalendar(owner, credentials, "https://caldav.icloud.com.example.test/cal", parse=Mock())
        api = ICloudCalendar(owner, credentials, COLLECTION, opener=network, parse=Mock())
        with self.assertRaises(PermissionError):
            api.events({}, NOW, NOW + timedelta(days=1))
        credentials.assert_not_called()
        network.open.assert_not_called()

    def test_refuses_xml_entities(self):
        network = Mock()
        network.open.return_value = Response(b'<!DOCTYPE d [<!ENTITY x "test">]><d>&x;</d>')
        parser = Mock()
        api = ICloudCalendar(Owner("issuer", "me"), lambda: ("fixture", "private"), COLLECTION,
                             opener=network, parse=parser)
        with self.assertRaises(RuntimeError):
            api.events(OWNER, NOW, NOW + timedelta(days=1))
        parser.assert_not_called()

    def test_caldav_report_parses_all_day_and_timed_events_through_real_parser(self):
        try:
            import icalendar
        except ImportError:
            self.skipTest("analyseur iCalendar facultatif absent")
        network = Mock()
        source = """BEGIN:VCALENDAR
VERSION:2.0
BEGIN:VEVENT
UID:all-day
DTSTART;VALUE=DATE:20261129
SUMMARY:Congé
END:VEVENT
BEGIN:VEVENT
UID:timed
DTSTART:20261129T110000Z
DURATION:PT30M
SUMMARY:Réunion
END:VEVENT
BEGIN:VEVENT
UID:cancelled
DTSTART:20261129T120000Z
STATUS:CANCELLED
SUMMARY:Annulé
END:VEVENT
END:VCALENDAR"""
        body = f'<d:multistatus xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav"><d:response><d:propstat><d:prop><c:calendar-data>{source}</c:calendar-data></d:prop><d:status>HTTP/1.1 200 OK</d:status></d:propstat></d:response></d:multistatus>'
        network.open.return_value = Response(body.encode())
        api = ICloudCalendar(Owner("issuer", "me"), lambda: ("fixture", "private"), COLLECTION,
                             opener=network, parse=icalendar.Calendar.from_ical)
        result = api.events(OWNER, NOW, NOW + timedelta(days=1))
        self.assertEqual([(event["title"], event["all_day"]) for event in result["items"]],
                         [("Congé", True), ("Réunion", False)])
        request = network.open.call_args.args[0]
        self.assertEqual(request.get_method(), "REPORT")
        self.assertIn(b'<c:expand start="20261129T090000Z"', request.data)
        self.assertEqual(request.full_url, COLLECTION)
