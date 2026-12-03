from herculean_audit.xbrl.excerpts import excerpt


def test_xml_lines_follow_crlf_rules_and_cap_output():
    xml = ("<document>\r\n" + ("x" * 5000) + "\r\n</document>").encode("utf-16")
    lines = excerpt(xml, 2)
    assert [line["line"] for line in lines] == [1, 2, 3]
    assert lines[1]["truncated"]
    assert len(lines[1]["text"]) == 4096
    assert excerpt(xml, 4) == []
