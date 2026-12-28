import unittest
from unittest.mock import patch

from monitoring.influx import InfluxV1, to_line_protocol
from monitoring.models import InfluxConfig, Sample


class InfluxTests(unittest.TestCase):
    def test_line_protocol_escapes_tags_and_types_fields(self) -> None:
        point = Sample(
            {"target": "host name", "type": "icmp_ping"},
            {"loss_percent": 100.0, "latency_mean_ms": 1.25, "count": 2},
            123,
        )

        self.assertEqual(
            to_line_protocol("network_ping", point),
            "network_ping,target=host\\ name,type=icmp_ping count=2i,latency_mean_ms=1.25,loss_percent=100.0 123",
        )

    def test_line_protocol_omits_empty_tags(self) -> None:
        point = Sample(
            {"resolved_ip": "", "target": "1.1.1.1"},
            {"loss_percent": 0.0},
            123,
        )

        self.assertEqual(
            to_line_protocol("network_ping", point),
            "network_ping,target=1.1.1.1 loss_percent=0.0 123",
        )

    def test_write_sends_credentials_in_header_not_url(self) -> None:
        config = InfluxConfig(
            url="http://influx:8086", database="db", username="user", password="secret"
        )
        with patch("monitoring.influx.urllib.request.urlopen") as urlopen:
            urlopen.return_value.__enter__.return_value.status = 204
            InfluxV1(config).write([Sample({"target": "a"}, {"count": 1}, 123)])

        request = urlopen.call_args.args[0]
        self.assertEqual(
            request.full_url, "http://influx:8086/write?db=db&precision=ns"
        )
        self.assertEqual(
            request.get_header("Authorization"), "Basic dXNlcjpzZWNyZXQ="
        )


if __name__ == "__main__":
    unittest.main()
