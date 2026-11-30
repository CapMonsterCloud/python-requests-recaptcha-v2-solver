import pytest

from form_parser import build_payload, parse_recaptcha_form, require_api_key

HTML = """
<form id="search" action="/search"><input name="q"></form>
<form action="check.php" method="POST">
  <input type="hidden" name="csrf" value="abc">
  <input type="text" name="email">
  <div class="g-recaptcha" data-sitekey="6Lcg7CMUAAAAANphynKgn9YAgA4tQ2KI_iqRyTwd"></div>
  <input type="submit" value="Send">
</form>"""


def test_picks_the_form_with_the_widget():
    f = parse_recaptcha_form(HTML, "https://site.test/captchas/page.php")
    assert f["sitekey"] == "6Lcg7CMUAAAAANphynKgn9YAgA4tQ2KI_iqRyTwd"
    assert f["action"] == "https://site.test/captchas/check.php"
    assert f["method"] == "post"
    assert f["fields"] == {"csrf": "abc", "email": ""}


def test_sitekey_from_script_url_when_no_attribute():
    html = '<form></form><iframe src="https://www.google.com/recaptcha/api2/anchor?k=6Lcg7CMUAAAAANphynKgn9YAgA4tQ2KI_iqRyTwd"></iframe>'
    assert parse_recaptcha_form(html, "https://s.test/")["sitekey"].startswith("6Lcg7")


def test_no_widget_is_a_clear_error():
    with pytest.raises(ValueError, match="sitekey"):
        parse_recaptcha_form("<form></form>", "https://s.test/")


def test_payload_and_api_key():
    assert build_payload({"csrf": "1"}, "T") == {"csrf": "1", "g-recaptcha-response": "T"}
    with pytest.raises(SystemExit):
        require_api_key({})
