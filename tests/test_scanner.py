"""Fictional discovery fixtures; no benchmark labels or model dependencies."""
from dataclasses import FrozenInstanceError
from time import perf_counter
import pytest
from redact.scanner import Candidate, scan


def discovered(text):
    return [(text[c.start:c.end], c.category) for c in scan(text)]


@pytest.mark.parametrize('text,expected', [
    ('Write to maya+repairs@example.com.', [('maya+repairs@example.com', 'EMAIL')]),
    ('Call +1 (202) 555-0147 ext. 23.', [('+1 (202) 555-0147 ext. 23', 'PHONE')]),
    ('Mobile: 202.555.0147 x23.', [('202.555.0147 x23', 'PHONE')]),
    ('I live at 18 Willow Street, unit 4B, Ottawa, ON K1A 0B1.',
     [('18 Willow Street, unit 4B, Ottawa, ON K1A 0B1', 'HOME_ADDRESS')]),
    ('My address is 18 Willow St., Apt 4B, Ottawa, ON K1A 0B1.',
     [('18 Willow St., Apt 4B, Ottawa, ON K1A 0B1', 'HOME_ADDRESS')]),
    ('I live at 42 Lantern Road, Ottawa. The gate opens tomorrow.',
     [('42 Lantern Road, Ottawa', 'HOME_ADDRESS')]),
    ('I live on Willow Street, in apartment 4B; the plumber arrives tomorrow.',
     [('Willow Street', 'HOME_ADDRESS'), ('apartment 4B', 'HOME_ADDRESS')]),
    ('Born May 12, 1998. Due June 3.', [('May 12, 1998', 'DOB'), ('June 3', 'DOB')]),
    ('Born 12 May 1998. Date: 05/12/1998.', [('12 May 1998', 'DOB'), ('05/12/1998', 'DOB')]),
    ('Born 1998-05-12.', [('1998-05-12', 'DOB')]),
    ('My tenant Maya Chen emailed me.', [('Maya Chen', 'PERSON')]),
    ('My name is Maya.', [('Maya', 'PERSON')]),
    ('Ask Élodie Martin and Zoe\u0308 Vale.', [('Élodie Martin', 'PERSON'), ('Zoe\u0308 Vale', 'PERSON')]),
    ('Rewrite this note: Maya Chen.', [('Maya Chen', 'PERSON')]),
])
def test_complete_candidate_spans(text, expected):
    assert discovered(text) == expected


def test_unicode_offsets_are_original_code_points_and_repeats_distinct():
    text = '😀 Maya Chen. Maya Chen.'
    result = scan(text)
    assert [(c.start, c.end) for c in result] == [(2, 11), (13, 22)]
    assert len({c.candidate_id for c in result}) == 2
    assert result == scan(text)
    assert all(c.rule_id.startswith('scanner-v2/') for c in result)


def test_candidates_are_immutable_and_do_not_store_original_text():
    candidate = scan('Contact maya@example.com.')[0]
    with pytest.raises(FrozenInstanceError):
        candidate.start = 0
    assert not hasattr(candidate, 'text')


@pytest.mark.parametrize('text', [
    '', 'Summarize three boxes arriving tomorrow.',
    'My birthday is next Tuesday.', 'Take 2 pills for 5 minutes on the way to the station.',
])
def test_clean_and_unsupported_formats_are_not_invented(text):
    assert scan(text) == ()


def test_adjacent_identifiers_and_nested_date_formats_remain_distinct():
    assert discovered('maya@example.com +1 202-555-0147; 1998-05-12') == [
        ('maya@example.com', 'EMAIL'), ('+1 202-555-0147', 'PHONE'), ('1998-05-12', 'DOB')]


@pytest.mark.parametrize('text', [None, b'hello', '\ud800', 'x' * 1201])
def test_invalid_source_is_rejected_without_echoing_content(text):
    with pytest.raises(ValueError) as error:
        scan(text)
    assert 'x' * 30 not in str(error.value)
    assert '\ud800' not in str(error.value)


def test_input_limit_is_inclusive():
    assert scan('x' * 1200) == ()


def test_name_titles_are_not_identifier_text():
    assert discovered('Professor Maya Chen will attend.') == [('Maya Chen', 'PERSON')]


def test_following_task_clauses_are_not_identifier_text():
    assert discovered('I live at 18 Willow Street, send the report tomorrow.') == [
        ('18 Willow Street', 'HOME_ADDRESS')]


def test_numeric_birthday_without_year_and_postal_boundary():
    assert discovered('My birthday is 05/12.') == [('05/12', 'DOB')]


def test_region_prefix_does_not_consume_a_following_word():
    assert discovered('I live at 18 Willow Street, Ottawa, send the report.') == [
        ('18 Willow Street, Ottawa', 'HOME_ADDRESS')]


@pytest.mark.parametrize('suffix', ['my plumber arrives tomorrow.', 'ZZ and then send the report.'])
def test_region_codes_do_not_consume_task_words_or_unknown_codes(suffix):
    assert discovered('I live at 18 Willow Street, Ottawa, '+suffix) == [
        ('18 Willow Street, Ottawa', 'HOME_ADDRESS')]


def test_supported_uppercase_regions_and_postcodes_stay_in_complete_address():
    assert discovered('My home is 18 Willow Street, Ottawa, ON K1A 0B1.') == [
        ('18 Willow Street, Ottawa, ON K1A 0B1', 'HOME_ADDRESS')]
    assert discovered('My home is 42 Lantern Road, Boston, MA 02108.') == [
        ('42 Lantern Road, Boston, MA 02108', 'HOME_ADDRESS')]


@pytest.mark.parametrize('text,expected', [
    # Names
    ('Mr. Okafor called.', [('Okafor', 'PERSON')]),
    ('Dear Rosa,\nthanks for the recipe.\n\nBest,\nOmar de la Cruz',
     [('Rosa', 'PERSON'), ('Omar de la Cruz', 'PERSON')]),
    ('First Name: Belinda\nLast Name: Hammond', [('Belinda', 'PERSON'), ('Hammond', 'PERSON')]),
    ('**Name:**\nFirst Name: Belinda', [('Belinda', 'PERSON')]),
    ('{"recipient_name": "Kerry"}', [('Kerry', 'PERSON')]),
    ('my name is maya chen and my sink leaks', [('maya chen', 'PERSON')]),
    ('My landlord Tomas came. The keys are with my cousin, so ask her or Tomas.',
     [('Tomas', 'PERSON'), ('Tomas', 'PERSON')]),
    ('J.R. Whitlock and Maya L. Chen signed.', [('J.R. Whitlock', 'PERSON'), ('Maya L. Chen', 'PERSON')]),
    ('April Jones and May Chen arrive in May.', [('April Jones', 'PERSON'), ('May Chen', 'PERSON')]),
    # Addresses
    ('Ship it to 42 NW 6th St, Boise, ID 83702.', [('42 NW 6th St, Boise, ID 83702', 'HOME_ADDRESS')]),
    ('I live at 18 Willow Street (unit 4B), Ottawa.', [('18 Willow Street (unit 4B), Ottawa', 'HOME_ADDRESS')]),
    ('My flat is apartment 2D at 405 Finch Road, in St. Albert, near a park.',
     [('apartment 2D at 405 Finch Road, in St. Albert', 'HOME_ADDRESS')]),
    ('We moved to 77 Harbour View Rd - Unit 6, Halifax, Nova Scotia B3H 1A1 today.',
     [('77 Harbour View Rd - Unit 6, Halifax, Nova Scotia B3H 1A1', 'HOME_ADDRESS')]),
    ('He lives at 453 State Rte 7.', [('453 State Rte 7', 'HOME_ADDRESS')]),
    ('My address is 365 Silk Tree.', [('365 Silk Tree', 'HOME_ADDRESS')]),
    ('i live on willow street in apartment 4b', [('willow street', 'HOME_ADDRESS'), ('apartment 4b', 'HOME_ADDRESS')]),
    # Dates
    ('Born on the 3rd day of March 1983.', [('3rd day of March 1983', 'DOB')]),
    ('Born March the twelfth, nineteen eighty-four.', [('March the twelfth, nineteen eighty-four', 'DOB')]),
    ('Born 12-May-1998, 1998/05/12 or 12.05.1998.',
     [('12-May-1998', 'DOB'), ('1998/05/12', 'DOB'), ('12.05.1998', 'DOB')]),
    ('She was born in May 1998.', [('May 1998', 'DOB')]),
    ('Born March 3,\n1983.', [('March 3,\n1983', 'DOB')]),
    # Contacts
    ('My cell is +44 20 7946 0958.', [('+44 20 7946 0958', 'PHONE')]),
    ('Text me at 555-0126.', [('555-0126', 'PHONE')]),
    ('Call 202 \u2013 555 \u2013 0147.', [('202 \u2013 555 \u2013 0147', 'PHONE')]),
    ('Dial two oh two five five five oh one four seven.', [('two oh two five five five oh one four seven', 'PHONE')]),
    ('maya [at] example [dot] com', [('maya [at] example [dot] com', 'EMAIL')]),
    ('Write to maya at example dot com.', [('maya at example dot com', 'EMAIL')]),
])
def test_v2_formats_are_complete_spans(text, expected):
    assert discovered(text) == expected


@pytest.mark.parametrize('text', [
    'Ticket 555-0126 is open.',
    'The unit tests pass and the units are cheap.',
    'Support is open 24/7. Add 1/2 cup of flour in 2-4 minutes.',
    'Host 192.168.10.12 runs version 1.2.3.4.',
    'Payment Information\nOrder Number\nShipping Address\nAccount Details',
    'It is a 5 minute drive and 3 blocks from the road.',
])
def test_lookalikes_without_a_cue_are_not_proposed(text):
    assert scan(text) == ()


def test_invisible_and_full_width_characters_keep_original_offsets():
    text = 'Send it to ma\u200bya@example.com, \uff11\uff18 Willow Street.'
    assert discovered(text) == [('ma\u200bya@example.com', 'EMAIL'), ('\uff11\uff18 Willow Street', 'HOME_ADDRESS')]


@pytest.mark.parametrize('unit', ['1 May ', '1 Aa St, ', 'a@', 'a dot ', 'one ', 'home at 1 ', 'St. N ', 'name: ', '1-', 'de la '])
def test_repetitive_input_at_the_limit_stays_fast(unit):
    started = perf_counter()
    scan((unit * 1200)[:1200])
    assert perf_counter() - started < 1


@pytest.mark.parametrize('text,expected', [
    ('Send it to PO Box 123.', [('PO Box 123', 'HOME_ADDRESS')]),
    ('My home is on Elm, #12.', [('#12', 'HOME_ADDRESS')]),
    ('It is near K1A 0B1 somewhere.', [('K1A 0B1', 'HOME_ADDRESS')]),
    ('My zip code is 02139.', [('02139', 'HOME_ADDRESS')]),
    ('Drop it at 365 Silk Tree, Reno, NV 89501.', [('365 Silk Tree, Reno, NV 89501', 'HOME_ADDRESS')]),
    ('I live at 14 Bay of Quinte Road, Belleville.', [('14 Bay of Quinte Road, Belleville', 'HOME_ADDRESS')]),
    ('I live on A Street.', [('A Street', 'HOME_ADDRESS')]),
    ('18 Willow Street\r\nOttawa, ON K1A 0B1', [('18 Willow Street\r\nOttawa, ON K1A 0B1', 'HOME_ADDRESS')]),
    ('Month: May, Day: 12, Year: 1998', [('Month: May, Day: 12, Year: 1998', 'DOB')]),
    ('Born 03 05 1998.', [('03 05 1998', 'DOB')]),
    ("My birthday is New Year's Eve.", [("New Year's Eve", 'DOB')]),
    ('3/4 is my birthday.', [('3/4', 'DOB')]),
    ('My bday is 5-12.', [('5-12', 'DOB')]),
    ('Signed M a y a C h e n', [('M a y a C h e n', 'PERSON')]),
    ('My tenant is April. The rent is due May 3.', [('April', 'PERSON'), ('May 3', 'DOB')]),
    ('Charlotte Church, Robert Bank, Minh Do and He Wei signed.',
     [('Charlotte Church', 'PERSON'), ('Robert Bank', 'PERSON'), ('Minh Do', 'PERSON'), ('He Wei', 'PERSON')]),
    ('My friend Minh Do is coming.', [('Minh Do', 'PERSON')]),
    ('Summarize the Maya Chen School records.', [('Maya Chen', 'PERSON')]),
    ('My number is 9 0 2 5 5 5 0 1 4 4.', [('9 0 2 5 5 5 0 1 4 4', 'PHONE')]),
])
def test_v2_cued_formats_and_ambiguous_names(text, expected):
    assert discovered(text) == expected


@pytest.mark.parametrize('text,expected', [
    ('My cell is +1 202-555-0147\n18 Willow Street is my home address.',
     [('+1 202-555-0147', 'PHONE'), ('18 Willow Street', 'HOME_ADDRESS')]),
    ('Call +1 202-555-0147 (2 bedrooms) or +44 20 7946 0958 2 times.',
     [('+1 202-555-0147', 'PHONE'), ('+44 20 7946 0958', 'PHONE')]),
    ('Call +33 6 12 34 56 78 2026-06-03.', [('+33 6 12 34 56 78', 'PHONE'), ('2026-06-03', 'DOB')]),
    ('Call +1 202-555-0147 / 202-555-0148.', [('+1 202-555-0147', 'PHONE'), ('202-555-0148', 'PHONE')]),
    ('I live at 18 Willow Street\nPlumbing Repair\nQuote please',
     [('18 Willow Street', 'HOME_ADDRESS')]),
    ('I was born May 12, 1998, 18 Willow Street is home.',
     [('May 12, 1998', 'DOB'), ('18 Willow Street', 'HOME_ADDRESS')]),
    ('Due May 12\n1500 units of version 1.10.12', [('May 12', 'DOB')]),
    ('maya@example.com-please reply', [('maya@example.com', 'EMAIL')]),
    ('My flight is at 7 Delta time and we delivered 3 Dell units.', []),
    ('Look at python dot org. Meet me at google dot com. Two people drive.', []),
])
def test_candidates_do_not_swallow_neighbouring_text(text, expected):
    assert discovered(text) == expected


@pytest.mark.parametrize('text,rule', [
    ('maya@example.com', 'email-v2'), ('I live at 18 Willow Street.', 'address-street-v2'),
    ('Please ask Tomas to call.', 'name-request-v1'),
])
def test_origin_names_the_most_specific_rule(text, rule):
    assert [c.rule_id for c in scan(text)] == ['scanner-v2/'+rule]


@pytest.mark.parametrize(('text', 'category', 'expected'), [
    ('My cell is 0044 20 7946 0958', 'PHONE', '0044 20 7946 0958'),
    ('My cell is 0049 151 23456789', 'PHONE', '0049 151 23456789'),
    ('My cell is +49 30/1234567', 'PHONE', '+49 30/1234567'),
    ('My cell is +44 20\n7946 0958', 'PHONE', '+44 20\n7946 0958'),
    ('My cell is +44 (20) 7946 (0958)', 'PHONE', '+44 (20) 7946 (0958)'),
    ('My cell is +44 (0)20 7946 0958', 'PHONE', '+44 (0)20 7946 0958'),
    ('My cell is +44  20  7946  0958', 'PHONE', '+44  20  7946  0958'),
    ('My cell is +44\u200920\u20097946\u20090958', 'PHONE', '+44\u200920\u20097946\u20090958'),
    ('My cell is +44\u201320\u20137946\u20130958', 'PHONE', '+44\u201320\u20137946\u20130958'),
    ('My cell is +65 6123 4567 30 boxes', 'PHONE', '+65 6123 4567'),
    ('My cell is +33 6 12 34 56 78 10 boxes', 'PHONE', '+33 6 12 34 56 78'),
    ('My cell is +7 495 123 45 67\n20 boxes', 'PHONE', '+7 495 123 45 67'),
    ('i live at 18 willow dr, please help', 'HOME_ADDRESS', '18 willow dr'),
    ('i live at 18 willow ln', 'HOME_ADDRESS', '18 willow ln'),
    ('i live at 18 willow ct', 'HOME_ADDRESS', '18 willow ct'),
    ('i live at 18 willow cres', 'HOME_ADDRESS', '18 willow cres'),
    ('i live at 18 willow circle', 'HOME_ADDRESS', '18 willow circle'),
    ('i live at 18 willow close', 'HOME_ADDRESS', '18 willow close'),
    ('I live at 18 Willow ln, Ottawa', 'HOME_ADDRESS', '18 Willow ln, Ottawa'),
    ('i live at 18 willow st., Ottawa, ON K1A 0B1', 'HOME_ADDRESS', '18 willow st., Ottawa, ON K1A 0B1'),
    ('i live at 18 willow ave., Boise, ID 83702', 'HOME_ADDRESS', '18 willow ave., Boise, ID 83702'),
    ('i live at 18 willow st. unit 4B, Ottawa', 'HOME_ADDRESS', '18 willow st. unit 4B, Ottawa'),
    ('i live at 18 willow dr. the tap leaks', 'HOME_ADDRESS', '18 willow dr.'),
    ('My cell is +64 3 123 4567\r\n12 Main Street', 'PHONE', '+64 3 123 4567'),
    ('My cell is +49 30 1234567 - 30 boxes', 'PHONE', '+49 30 1234567'),
    ('My cell is +44 7911 1234\n56', 'PHONE', '+44 7911 1234\n56'),
    ('i live at 14 bay of quinte road', 'HOME_ADDRESS', '14 bay of quinte road'),
    ('I live at 9 Hill and Dale Road, Boise', 'HOME_ADDRESS', '9 Hill and Dale Road, Boise'),
    ('date_of_birth: 3/4', 'DOB', '3/4'),
    ("My b'day is 3/4", 'DOB', '3/4'),
    ('Minh Do Nguyen signed the lease.', 'PERSON', 'Minh Do Nguyen'),
    ('My tenant is Minh Do Nguyen. Draft a letter.', 'PERSON', 'Minh Do Nguyen'),
    ('My tenant is John Still.', 'PERSON', 'John Still'),
    ('My tenant is Do Kwon.', 'PERSON', 'Do Kwon'),
    ('Best,\r\nMaya', 'PERSON', 'Maya'),
    ('First Name:\r\nBelinda', 'PERSON', 'Belinda'),
])
def test_recheck_findings_are_whole_and_exact(text, category, expected):
    assert [text[c.start:c.end] for c in scan(text) if c.category == category] == [expected]


@pytest.mark.parametrize('text', [
    'I have 12 friends who live close',
    'at 9 Eastern Time, please call',
    'We looked at example dot com',
])
def test_recheck_ordinary_text_is_not_proposed(text):
    assert scan(text) == ()
