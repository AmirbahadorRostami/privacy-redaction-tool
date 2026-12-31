"""Bounded, model-free proposals; a match is not a privacy decision.

Coordinates always index the exact original Python string. Pattern and lexicon
changes require a new SCANNER_REVISION and detector configuration revision.
"""
from dataclasses import dataclass
import re

from .contracts import CATEGORIES, _label, _require, _utf8

SCANNER_REVISION = 'scanner-v2'
LEXICON_REVISION = 'english-cues-v2'
MAX_INPUT_CHARS = 1200


@dataclass(frozen=True)
class Candidate:
    candidate_id: str
    start: int
    end: int
    category: str
    rule_id: str

    def __post_init__(self):
        _label(self.candidate_id, 'candidate_id')
        _label(self.rule_id, 'rule_id')
        _require(type(self.start) is int and type(self.end) is int
                 and 0 <= self.start < self.end, 'candidate span')
        _require(type(self.category) is str and self.category in CATEGORIES,
                 'candidate category')


# Every repetition is bounded. Input length is bounded before any matching.
# _S is one inline space. _GAP also allows one line break, for wrapped values.
_S = r'[ \t\u00a0\u2000-\u200a\u202f\u3000]'
_GAP = r'(?:' + _S + r'{1,3}|' + _S + r'{0,3}\r?\n' + _S + r'{0,3})'
_HYPHEN = r'\-\u2010-\u2015\u2212'


def _words(text):
    return '(?:' + '|'.join(text.split()) + ')'


# EMAIL -----------------------------------------------------------------------
_LOCAL = r'\w[\w.!#$%&\x27*+/=?^`{|}~\-]{0,63}'
_DOMAIN = r'(?:[A-Za-z0-9][A-Za-z0-9\-]{0,62}\.){1,5}[A-Za-z]{2,24}'
_AT = r'(?:[\[({<]' + _S + r'?at' + _S + r'?[\])}>]|@)'
_DOT = r'(?:' + _S + r'{0,2}[\[({<]' + _S + r'?(?:dot|\.)' + _S + r'?[\])}>]' + _S + r'{0,2}|\.)'
_LABEL = r'[A-Za-z0-9][A-Za-z0-9\-]{0,62}'
_EMAIL_PATTERNS = (
    ('email-v2', re.compile(r'(?<![\w.+%\-])' + _LOCAL + '@' + _DOMAIN + r'(?![\w@])')),
    # maya [at] example [dot] com, maya @ example.com
    ('email-obfuscated-v1', re.compile(
        r'(?<![\w.+%\-])\w[\w.+\-]{0,63}(?:' + _DOT + r'\w[\w+\-]{0,30}){0,2}'
        + _S + r'{0,2}' + _AT + _S + r'{0,2}' + _LABEL
        + r'(?:' + _DOT + _LABEL + r'){0,3}' + _DOT + r'[A-Za-z]{2,24}(?![\w@])', re.I)),
    # maya at example dot com, maya dot chen at example dot com
    ('email-spoken-v1', re.compile(
        r'(?<![\w.+%\-])(?!(?:me|us|him|her|them|it|look|looking|looked|am|meet|find|out|is|are|was|work|works|live|'
        r'lives|available|hosted|here|there|online|documented|docs|page|site|up|or|and)\b)\w[\w.+\-]{0,63}(?:' + _S + r'dot' + _S + r'\w[\w+\-]{0,30}){0,2}'
        + _S + r'at' + _S + _LABEL + r'(?:' + _S + r'dot' + _S + _LABEL + r'){1,4}(?![\w@\-])', re.I)),
)

# PHONE -----------------------------------------------------------------------
_PSEP = r'(?:' + _S + r'{0,2}[.\u00b7/' + _HYPHEN + r']' + _S + r'{0,2}|' + _GAP + r')?'
_ISEP = r'(?:' + _S + r'?[.' + _HYPHEN + r']' + _S + r'?|/|' + _S + r'{1,2}|' + _S + r'?\r?\n)?'
# Longest national number for common country codes; other codes share one limit.
_NATIONAL_DIGITS = {'30': 10, '31': 9, '32': 9, '33': 9, '34': 9, '351': 9, '353': 9, '41': 9, '44': 10, '45': 8,
                    '46': 9, '47': 8, '48': 9, '52': 10, '55': 11, '60': 10, '61': 9, '63': 10, '64': 10, '65': 8,
                    '852': 8, '86': 11, '90': 10, '91': 10, '92': 10, '971': 9, '972': 9}
_EXT = (r'(?:[ \t]*,?[ \t]*(?:ext(?:ension)?\.?|x|#)[ \t]*[0-9]{1,6})?(?!\w)')
_PHONE_CUE = re.compile(r'\b(?:phone|telephone|tel|mobile|cell|cellphone|landline|whatsapp|fax|call|text|'
              r'dial|ring|reach(?:ed)?|number|sms)\b', re.I)
_DIGIT_WORD = _words('zero oh one two three four five six seven eight nine')
_PHONE_PATTERNS = (
    ('phone-nanp-v2', 0, re.compile(
        r'(?<![\w+])(?:(?:\+[1-9][0-9]{0,2}|(?:001|1)(?=[ \t.\-(/]))' + _PSEP + r')?'
        r'(?:\(' + _S + r'?[0-9]{3}' + _S + r'?\)|[0-9]{3})' + _PSEP + r'[0-9]{3}' + _PSEP
        + r'[0-9]{4}' + _EXT, re.I)),
    # Country code 1 belongs to the pattern above. _cut_phone() also limits the length.
    ('phone-international-v1', 0, re.compile(
        r'(?<![\w+])(?:\+|00)[2-9][0-9]{0,2}\)?' + _ISEP + r'(?:\(0\)' + _S + r'?)?(?:\([0-9]{1,5}\)|[0-9]{1,5})'
        r'(?:' + _ISEP + r'(?:\([0-9]{2,5}\)|[0-9]{2,5})){1,5}' + _EXT, re.I)),
    # Common reference-number shapes, so scan() also requires a phone cue just before.
    ('phone-local-v1', 0, re.compile(
        r'(?<![\w+])(?:(?:0[0-9]{1,4}' + _PSEP + r'[0-9]{3,4}' + _PSEP
        + r'[0-9]{3,4}|[0-9]{3}[ .' + _HYPHEN + r'][0-9]{4})' + _EXT + r')', re.I)),
    ('phone-spaced-digits-v1', 0, re.compile(r'(?<![\w+])[0-9](?:[ \-.][0-9]){9,10}(?![\w])')),
    ('phone-words-v1', 0, re.compile(
        r'\b' + _DIGIT_WORD + r'(?:[ \t,\-]{1,3}' + _DIGIT_WORD + r'){6,14}\b', re.I)),
)

# DOB: any calendar date is a proposal ------------------------------------------
_MONTH = (r'(?:January|February|March|April|May|June|July|August|September|October|November|'
          r'December|(?:Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sept|Sep|Oct|Nov|Dec)\.?)')
_DAY = r'(?:3[01]|[12][0-9]|0?[1-9])(?:' + _S + r'?(?:st|nd|rd|th))?'
_UNIT_ORDINAL = _words('first second third fourth fifth sixth seventh eighth ninth')
_DAY_WORD = (r'(?:' + _words('tenth eleventh twelfth thirteenth fourteenth fifteenth sixteenth '
             'seventeenth eighteenth nineteenth twentieth thirtieth')
             + r'|(?:twenty|thirty)[ \-]' + _UNIT_ORDINAL + r'|' + _UNIT_ORDINAL + r')')
_NUMBER_WORD = _words('oh one two three four five six seven eight nine ten eleven twelve thirteen '
                      'fourteen fifteen sixteen seventeen eighteen nineteen twenty thirty forty '
                      'fifty sixty seventy eighty ninety')
_YEAR = (r'(?:(?:1[89]|20)[0-9]{2}|[\x27\u2019][0-9]{2}|(?:nineteen|twenty|two' + _S + r'thousand)'
         r'(?:[ \-](?:and[ \-])?' + _NUMBER_WORD + r'){0,3})')
_DSEP = r'(?:' + _S + r'?[/.' + _HYPHEN + r']' + _S + r'?\n?)'
_IN_YEAR = r'(?:,?' + _GAP + r'(?:of' + _S + r')?' + _YEAR + r')?(?!\w)'
_N12, _N31 = r'(?:1[0-2]|0?[1-9])', r'(?:3[01]|[12][0-9]|0?[1-9])'
_BIRTH_CUE = r'(?<![^\W_])(?:born|birthdays?|birth|birthdate|b[\-\x27\u2019]?day|dob|b\.)(?![^\W_])[^\n\d]{0,30}?'
_NEAR_BIRTH = re.compile(r'(?<![^\W_])(?:born|birth\w*|b[\-\x27\u2019]?day|dob|turns|turning|turned)(?![^\W_])', re.I)
_DATE_PATTERNS = (
    ('date-short-v2', 0, re.compile(
        r'(?<![\w.$/])(?!(?:1/[2-8]|2/3|3/[48]|5/8|7/8|24/7)(?![\w/]))(?:' + _N31 + r'/' + _N31
        + r'|(?=0|[0-9]{2}[' + _HYPHEN + r']0)' + _N31 + r'[' + _HYPHEN + r']' + _N31 + r')(?![\w/])')),
    # Also fractions, ranges and "24/7", so scan() requires a birth word on either side.
    ('date-short-ambiguous-v1', 0, re.compile(
        r'(?<![\w.$/])' + _N31 + r'[/' + _HYPHEN + r']' + _N31 + r'(?![\w/])')),
    ('date-iso-v2', 0, re.compile(r'(?<![\w.])[0-9]{4}' + _DSEP + r'[01]?[0-9]' + _DSEP
                                  + r'[0-3]?[0-9](?!\.?[0-9]|(?!T00)\w)')),
    ('date-numeric-v2', 0, re.compile(r'(?<![\w.+])(?<![Vv]ersion )[0-9]{1,2}' + _DSEP + r'[0-9]{1,2}' + _DSEP
                                      + r'(?:[0-9]{4}|[0-9]{2})(?!\.?[0-9]|\w)')),
    ('date-month-v2', 0, re.compile(r'\b' + _MONTH + _GAP + r'(?:the' + _S + r')?(?:' + _DAY + r'|'
                                    + _DAY_WORD + r')(?!\w)' + _IN_YEAR, re.I)),
    ('date-day-v2', 0, re.compile(r'\b(?:' + _DAY + r'|' + _DAY_WORD + r')' + _GAP + r'(?:of' + _S
                                  + r'{1,3})?' + _MONTH + r'(?!\w)' + _IN_YEAR, re.I)),
    ('date-joined-v1', 0, re.compile(
        r'(?<!\w)(?:' + _DAY + _DSEP + _MONTH + _DSEP + r'(?:[0-9]{4}|[0-9]{2})|' + _MONTH + _DSEP
        + _DAY + _DSEP + r'(?:[0-9]{4}|[0-9]{2})|[0-9]{4}(?:' + _DSEP + r'|' + _S + r')' + _MONTH
        + r'(?:' + _DSEP + r'|' + _S + r')' + _DAY + r')(?!\w)', re.I)),
    # 03 05 1998, 1998 05 03
    ('date-spaced-v1', 0, re.compile(
        r'(?<![\w.\-+/])(?:' + _N31 + _S + _N31 + _S + r'(?:19|20)[0-9]{2}|(?:19|20)[0-9]{2}' + _S + _N12 + _S + _N31
        + r')(?!' + _S + r'?[\-]?[0-9]|\w)')),
    # 5th day of March, March of 1998 on the 5th
    ('date-phrase-v1', 0, re.compile(
        r'\b(?:(?:' + _DAY + r'|' + _DAY_WORD + r')' + _S + r'day' + _GAP + r'(?:of|in)' + _S + _MONTH + _IN_YEAR + r'|'
        + _MONTH + r'(?:,?' + _S + r'(?:of' + _S + r')?' + _YEAR + r')?,?' + _S + r'on' + _S + r'the' + _S + r'(?:' + _DAY + r'|'
        + _DAY_WORD + r')(?!\w))', re.I)),
    # Split form fields: Month: May, Day: 12, Year: 1998
    ('date-fields-v1', 0, re.compile(
        r'\b(?:(?:birth' + _S + r'?)?(?:day|month|year)' + _S + r'?[:=]' + _S + r'?(?:' + _MONTH + r'|[0-9]{1,4})(?!\w)[,;|/ \t\n]{0,4}){2,3}(?<![,;|/ \t\n])', re.I)),
    # A bare month and year or an unseparated date is a proposal only after a birth cue.
    ('date-birth-cue-v1', 1, re.compile(
        _BIRTH_CUE + r'(?<!\w)((?:19|20)[0-9]{2}(?:,' + _S + r'?' + _MONTH + _S + _DAY + r')?|' + _DAY + r'(?<=[a-z])(?!'
        + _S + r'(?:of|day|' + _MONTH + r')\b)|(?:New' + _S + r'Year(?:[\x27\u2019]?s)?(?:' + _S + r'(?:Day|Eve))?|Christmas(?:' + _S
        + r'(?:Day|Eve))?|Boxing' + _S + r'Day|Valentine[\x27\u2019]?s(?:' + _S + r'Day)?|Halloween|Leap' + _S + r'Day|'
        r'Canada' + _S + r'Day|Independence' + _S + r'Day)|' + _N31 + _S + r'?[|,]' + _S + r'?' + _N31 + _S + r'?[|,]' + _S + r'?[0-9]{4}|' + _MONTH + r'(?:,?' + _S + r'(?:of' + _S + r')?)[0-9]{4}|[0-9]{8}|'
        + _N12 + _DSEP + r'[0-9]{4}|' + _N31 + _S + r'?[.]' + _S + r'?' + _N31 + r'|'
        + _N31 + _S + r'?[/' + _HYPHEN + r']' + _S + r'?' + _N31 + r')(?!\w)', re.I)),
)

# HOME_ADDRESS ------------------------------------------------------------------
_WORD = r'[^\W\d_](?:[^\W\d_]|[\u0300-\u036f\x27\u2019\-]){0,39}'
_CAP_WORD = r'[A-ZÀ-ÖØ-Þ][\w\u0300-\u036f\x27\u2019\-]{0,39}'
# Words that never belong inside a street name, such as "5 minutes from the road".
_NOT_STREET = (r'(?!(?:a|an|and|are|as|at|by|for|from|have|in|into|is|it|its|my|near|of|off|on|onto|'
               r'or|our|out|per|than|that|the|their|then|this|to|via|was|were|will|with|your|'
               r'way|people|persons?|boxes|dogs|minutes?|mins?|hours?|hrs?|days?|weeks?|months?|years?|miles?|km|kilomet(?:er|re)s?|'
               r'blocks?|am|pm|a\.m|p\.m)\b)')
_ORDINAL = r'[0-9]{1,3}(?:st|nd|rd|th)'
_DIRECTION = r'(?:N\.?E|N\.?W|S\.?E|S\.?W|N|S|E|W|North|South|East|West|North(?:east|west)|South(?:east|west))\.?'
_SUFFIX = (r'(?:Street|Str|St|Road|Rd|Avenue|Aven|Ave|Av|Lane|Ln|Drive|Dr|Boulevard|Blvd|Court|Crt|Ct|'
           r'Way|Crescent|Cres|Cr|Place|Pl|Terrace|Terr|Ter|Circle|Cir|Trail|Trl|Tr|Parkway|Pkwy|'
           r'Square|Sq|Close|Loop|Row|Alley|Aly|Walk|Path|Plaza|Plz|Mews|Grove|Gardens?|Gate|Heights|'
           r'Hts|Hill|Ridge|Run|Cove|Cv|Point|Pointe|Pt|Landing|Lndg|Crossing|Xing|Common|Commons|'
           r'Green|Quay|Wharf|Expressway|Expy|Bypass|Highway|Hwy|Pike|Turnpike|Tpke|Rise|Vale|View|'
           r'Park|Esplanade|Promenade|Causeway|Bend|Glen|Hollow|Manor|Meadows?|Passage|Broadway)\.?')
_CORE_SUFFIX = (r'(?:Street|Road|Avenue|Lane|Drive|Boulevard|Court|Way|Crescent|Place|Terrace|Circle|'
                r'Parkway|Trail|Close|St\.?|Rd\.?|Ave\.?|Ln\.?|Dr\.?|Blvd\.?|Ct\.?|Cres\.?|Pkwy\.?)')
_LOWER_SUFFIX = (r'(?:' + _words('street road avenue lane drive boulevard court crescent terrace parkway way place '
                                 'circle trail close')
                 + r'(?!\w)|' + _words('st rd ave dr ln ct blvd cres pkwy') + r'\.?)')
# In lowercase these are also everyday words, so scan() requires a home cue before them.
_EVERYDAY_SUFFIX = re.compile(r'[0-9]\D*\b(?:circle|trail|close)$')
_HOUSE = r'(?:[0-9]{1,5}[A-Za-z]?' + _S + r'?[\-\u2013]' + _S + r'?)?[0-9]{1,6}(?:[A-Za-z]|' + _S + r'1/2)?'
_ROUTE = (r'(?:(?:' + _WORD + _S + r'{1,2}){0,2}(?:Highway|Hwy|Route|Rte|Road|Rd|Interstate|Concession|'
          r'Line|Sideroad|FM|CR)\.?' + _S + r'{1,2}[0-9]{1,4}[A-Z]?)')
# "Bay of Quinte Road": a connector counts only between capitalized words.
_JOINED_NAME = (r'(?-i:' + _CAP_WORD + _S + r'{1,2}(?:of|on)' + _S + r'{1,2}(?:the' + _S + r'{1,2})?(?=[A-Z]))?')
_JOINED_STREET = (r'(?-i:(?:' + _CAP_WORD + _S + r'{1,2}){1,2}(?:of|on|and|by)' + _S + r'{1,2}(?:the' + _S + r'{1,2})?(?=[A-Z]))?')
_STREET = (r'(?:' + _DIRECTION + _S + r'{1,2})?' + _JOINED_STREET + r'(?:' + _NOT_STREET + r'(?:' + _WORD + r'|(?:St|Mt|Ft|Dr|[A-Z])\.|' + _ORDINAL + r'|[0-9]{1,2})'
           + _S + r'{1,2}){1,5}?(?:(?-i:(?=[A-Z]))(?:' + _CORE_SUFFIX + r'|' + _SUFFIX + r')|' + _LOWER_SUFFIX + r')(?!\w)(?:' + _S + r'{1,2}(?-i:' + _DIRECTION + r')(?!\w))?')
_NUMBER_NAME = _words('one two three four five six seven eight nine ten eleven twelve')
_UNIT_ID = (r'(?:(?:no\.?|number|\#)' + _S + r'?)?(?:(?=[A-Za-z\-]{0,4}[0-9])[A-Za-z0-9][A-Za-z0-9\-]{0,9}|'
            r'(?-i:[A-Z])|' + _NUMBER_NAME + r')(?!\w)')
_UNIT = (r'(?:(?:unit|apartment|apt\.?|suite|ste\.?|flat|penthouse|ph)' + _S + r'{0,2}' + _UNIT_ID
         + r'|\#' + _S + r'?[A-Za-z]?[0-9]{1,5}[A-Za-z]?(?!\w))')
_FLOOR = (r'(?:(?:floor|fl\.?|level|building|bldg\.?|lot|room|rm\.?|tower)' + _S + r'{1,2}' + _UNIT_ID
          + r'|(?:' + _ORDINAL + r'|ground|main|top|upper|lower)' + _S + r'(?:floor|level|unit)|basement(?:'
          + _S + r'(?:unit|apartment|suite))?)')
_JOIN = r'(?:' + _S + r'{0,2}(?:[,;(/|]|[\-\u2013\u2014])?' + _GAP + r'\(?|,)'
_REGION_CODE = (r'(?:AB|BC|MB|NB|NL|NS|NT|NU|ON|PE|QC|SK|YT|'
                r'AL|AK|AZ|AR|CA|CO|CT|DE|DC|FL|GA|HI|ID|IL|IN|IA|KS|KY|LA|ME|'
                r'MD|MA|MI|MN|MS|MO|MT|NE|NV|NH|NJ|NM|NY|NC|ND|OH|OK|OR|PA|RI|'
                r'SC|SD|TN|TX|UT|VT|VA|WA|WV|WI|WY|PR)')
_REGION_NAME = (r'(?:Alberta|British Columbia|Manitoba|New Brunswick|Newfoundland and Labrador|Newfoundland|'
                r'Nova Scotia|Northwest Territories|Nunavut|Ontario|Prince Edward Island|Quebec|Québec|'
                r'Saskatchewan|Yukon|Alabama|Alaska|Arizona|Arkansas|California|Colorado|Connecticut|'
                r'Delaware|District of Columbia|Florida|Georgia|Hawaii|Idaho|Illinois|Indiana|Iowa|Kansas|'
                r'Kentucky|Louisiana|Maine|Maryland|Massachusetts|Michigan|Minnesota|Mississippi|Missouri|'
                r'Montana|Nebraska|Nevada|New Hampshire|New Jersey|New Mexico|New York|North Carolina|'
                r'North Dakota|Ohio|Oklahoma|Oregon|Pennsylvania|Rhode Island|South Carolina|South Dakota|'
                r'Tennessee|Texas|Utah|Vermont|Virginia|Washington|West Virginia|Wisconsin|Wyoming)')
_CA_POST = r'[A-Z][0-9][A-Z][ \t\-]?[0-9][A-Z][0-9]'
_POST = r'(?:' + _CA_POST + r'|[0-9]{5}(?:-[0-9]{4})?|[A-Z]{1,2}[0-9][0-9A-Z]?[ \t][0-9][A-Z]{2})'
_CALENDAR = (r'(?:January|February|March|April|May|June|July|August|September|October|November|December|'
             r'Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday|Spring|Summer|Autumn|Fall|Winter)')
_LOCALITY = (r'(?:(?:the' + _S + r')?(?:[Cc]ity|[Tt]own|[Tt]ownship|[Vv]illage|[Bb]orough|[Hh]amlet) of' + _S + r')?(?!(?:' + _CALENDAR + r'|[A-Z]{2})\b)(?:(?:St|Ste|Mt|Ft)\.' + _S + r')?(?:' + _CAP_WORD + _S + r'{1,2}){0,2}' + _CAP_WORD)
_REGION_POST = (r'(?:(?:' + _REGION_NAME + r'|' + _REGION_CODE + r')(?!\w)(?:' + _JOIN + _POST + r'(?!\w))?|'
                + _POST + r'(?!\w))')
_COUNTRY = r'(?:Canada|United States(?: of America)?|USA|U\.S\.A?\.?|United Kingdom|UK)(?!\w)'
# A place on the next line counts only with a region or postal code after it.
_PLACE = (r'(?-i:(?:(?:' + _S + r'{0,2},(?:' + _S + r'{1,2}in)?' + _S + r'{0,2}|' + _S + r'{1,2}in' + _S + r'{1,2})'
          + _LOCALITY + r'(?:' + _JOIN + _REGION_POST + r')?|' + _S + r'(?!(?:Thanks|Thank|Please|Urgent)\b)' + _LOCALITY + r'(?=' + _S + r'?(?:[.;)\n]|$))|'
          + _JOIN + _LOCALITY + _JOIN + _REGION_POST
          + r'|' + _JOIN + _REGION_POST + r')(?:' + _JOIN + _COUNTRY + r')?)')
_TRAILING_UNIT = r'(?-i:' + _S + r'{1,2}(?:[A-Z]-?[0-9]{0,4}|[0-9]{1,5}[A-Z]?)(?=' + _S + r'{0,3}(?:[,.;|)\n]|$)))'
_TAIL = r'(?:(?:' + _JOIN + r'(?:' + _UNIT + r'|' + _FLOOR + r')\)?){1,2}|' + _TRAILING_UNIT + r')?(?:' + _PLACE + r'){0,2}(?:' + _JOIN + r'(?:' + _UNIT + r'|' + _FLOOR + r'))?'
_HOME_CUE = (r'\b(?:address|live|lives|living|lived|reside|resides|residing|resident of|residence|home|'
             r'house|moved|moving|staying|mail(?:ing)?|located)\b')
_NEAR_HOME = re.compile(_HOME_CUE, re.I)
_NUMBERED_NAME = (
    r'(?-i:' + _S + r'{1,2}(?!' + _CALENDAR + r'\b|(?:AM|PM|USD|CAD)\b|[A-Z][a-z]{3,8} Time\b)(?:' + _DIRECTION + _S + r'{1,2}[0-9]{1,4}|' + _CAP_WORD
    + r')(?:' + _S + r'{1,2}(?:' + _CAP_WORD + r'|[0-9]{1,4}|' + _ORDINAL + r')){0,3})')
_ADDRESS_PATTERNS = (
    ('address-street-v2', 0, re.compile(
        r'(?<![\w$#.])(?<![0-9]:)(?:(?:' + _UNIT + r'|' + _FLOOR + r')(?:' + _JOIN + r'|' + _S + r'?[\-\u2013]' + _S + r'?|' + _S + r'(?:at|of|in)' + _S + r'))?'
        # A date's year is not a house number: "May 12, 1998, 18 Willow Street".
        + r'(?!(?:19|20)[0-9]{2}(?:,|' + _S + r'{1,2}[0-9]+' + _S + r'))(?:' + _HOUSE + r'(?:,(?=' + _S + r'{1,2}[A-Za-z]))?|(?:'
        + _NUMBER_WORD + r'[ \-]){0,3}' + _NUMBER_WORD + r'(?=' + _S + r'{1,2}(?-i:[A-Z])))' + _S + r'{1,2}(?:' + _ROUTE + r'(?!\w)|' + _STREET + r')' + _TAIL, re.I)),
    # A numbered name with no street word, only straight after a home or address cue.
    ('address-labeled-v1', 1, re.compile(
        r'(?:' + _HOME_CUE + r'[^\w\n]{0,30}(?:(?:is|at|to|in|now|on)\b[^\w\n]{0,3}){0,3}\n?[^\w\n]{0,4})('
        + _HOUSE + _NUMBERED_NAME + _TAIL + r')', re.I)),
    # i live at 14 bay of quinte road
    ('address-joined-lower-v1', 1, re.compile(
        _HOME_CUE + r'[^\w\n]{0,3}(?:(?:is|at|to|in|on)\b[^\w\n]{0,3}){0,2}(' + _HOUSE + _S + r'{1,2}(?:' + _NOT_STREET + _WORD + _S
        + r'{1,2}){1,2}(?:of|and|by)' + _S + r'(?:the' + _S + r')?(?:' + _NOT_STREET + _WORD + _S + r'{1,2}){1,2}?' + _LOWER_SUFFIX
        + r'(?!\w)' + _TAIL + r')', re.I)),
    # Elsewhere "at 7 Delta" is usually not an address, so a place must follow.
    ('address-located-v1', 1, re.compile(
        r'\b(?:at|to|from)' + _S + r'{1,2}(' + _HOUSE + _NUMBERED_NAME + r'(?:' + _JOIN + _UNIT + r')?(?=,)' + _PLACE + r')', re.I)),
    ('address-box-v1', 0, re.compile(
        r'\b(?:P\.?' + _S + r'?O\.?' + _S + r'?Box|R\.?R\.?' + _S + r'?\#?)' + _S + r'{0,2}[0-9]{1,6}(?!\w)(?:' + _PLACE + r')?', re.I)),
    ('address-component-v2', 0, re.compile(
        r'\b(?:(?=A' + _S + r'(?:Street|St|Avenue|Ave)\b)|(?i:' + _NOT_STREET + r'))' + _JOINED_NAME + r'(?:(?:' + _CAP_WORD + r'|' + _ORDINAL + r')' + _S + r'{1,2}){1,4}?(?i:' + _CORE_SUFFIX + r')(?!\w)')),
    ('address-component-lower-v1', 1, re.compile(
        _HOME_CUE + r'[^\n.!?\d]{0,30}\b(?:on|off|at|near)' + _S + r'((?:' + _NOT_STREET + _WORD + _S + r'){1,3}?'
        + _LOWER_SUFFIX + r')(?!\w)', re.I)),
    ('address-unit-v2', 0, re.compile(
        r'(?<!\w)(?:unit|apartment|apt\.?|suite|flat)' + _S + r'{0,2}' + _UNIT_ID, re.I)),
    ('address-hash-unit-v1', 1, re.compile(
        _HOME_CUE + r'[^\n.!?]{0,40}?(\#' + _S + r'?[A-Za-z]?[0-9]{1,5}[A-Za-z]?)(?!\w)', re.I)),
    ('address-postal-v1', 0, re.compile(r'(?<!\w)' + _CA_POST + r'(?!\w)')),
    ('address-zip-v1', 1, re.compile(
        r'\b(?:zip|postal|postcode)\b[^\n\d]{0,20}([0-9]{5}(?:-[0-9]{4})?)(?!\w)', re.I)),
)

# PERSON ------------------------------------------------------------------------
_NAME_WORD = re.compile(_WORD)
# Bounded title-case exclusions, not an NER model. Common given names and surnames
# (Mark, Grant, Page, Price, Cook, Case) are left out on purpose.
_NON_NAMES = frozenset(word.casefold() for word in """
a about above account accounts action actions add additional address after agreement all also amount an
and annual any anyone apartment application appointment approval are arrange as ask assessment at author
authorization balance bank be because before below best between billing birth birthday biography book born both but by call can
card category certificate change check city claim clinic code comments community company compare complete
compliance condition confirm confirmation construction contact contract cost could county coverage create
credit customer data date dates dear debit deadline deliver delivery department description detail details
device did directions discuss do doctor document does dr draft due each edit education email emergency
employee employer employment energy equipment event every everyone explain fee feedback financial find
first follow for form format free from full general get give good greetings group guest guide had has have
he health hello help her here hey hi his history home hours how however i id identification identifier if
ignore in inc include information inspection instructions insurance into invoice is issue issues it item
items its job just keep last leave legal let letter level library license list llc location ltd mail
maintenance make management manager medical meet meeting member message method miss mobile model mr mrs ms
museum my name need network never new next no not note notes notice now number of office on once one online only or
order other our out owner package party password patient payment period permit personal phone plan please
policy prepare press private procedure product professor program project property provide public published
purchase put quality question questions reach read reason receipt receive record records reference regards
registration regarding remind remove rental repair replace reply report request requested required requirements
residence respond response results return review rewrite risk safety sale sales say schedule school section
security see send service services share shall she shipment shipping should show sign signature since sincerely
signed so social some someone special start state statement status step steps still subject submit such summarize
summary support system table tax team telephone tell tenant terms test text thank thanks that the their them
then there these they this those time title to today tomorrow total track tracking transaction translate
treatment try turn type unit update us use user vehicle verification verify via visit warranty was we were
what when where whether which while who why with work would write year years yes yesterday you your yours
landlord client applicant recipient sender owner witness
january february march september october november december feb mar apr jul aug sep sept oct nov dec
monday tuesday wednesday thursday friday saturday sunday
""".split())
# Month names that are also given names or surnames count only next to another name.
_MONTH_NAMES = frozenset(('april', 'may', 'june', 'july', 'august', 'jan', 'jun'))
# Excluded words that are also surnames count at the end of a name: Minh Do, Maya Best.
_ALSO_SURNAMES = frozenset('an bank best call card child do free good he her how long read see so to you'.split())
# These can also sit inside a name (Minh Do Nguyen) or, after a cue, open it (Do Kwon).
_INNER_SURNAMES = _ALSO_SURNAMES - frozenset(('call', 'see', 'to', 'you'))
# These mark a registered company, not a person.
_COMPANY = frozenset(('inc', 'llc', 'ltd', 'corp'))
_PARTICLE = _words('de la del della da das di dos du el al bin ibn van von der den ter y')
_NAME_TOKEN = r'(?-i:' + _CAP_WORD + r')'
_NAME_RUN = (r'(?-i:(?:[A-ZÀ-ÖØ-Þ]\.' + _S + r'?){0,2}' + _CAP_WORD + r'(?:' + _S + r'{1,2}(?:(?:' + _PARTICLE + _S
             + r'){1,2})?(?:[A-ZÀ-ÖØ-Þ]\.(?!\w)|' + _CAP_WORD + r')){0,3})')
_RELATION = (r'(?:tenant|landlord|landlady|roommate|flatmate|neighbou?r|child|kid|daughter|son|mother|mom|mum|'
             r'father|dad|sister|brother|sibling|wife|husband|spouse|partner|fianc[eé]e?|girlfriend|boyfriend|'
             r'friend|cousin|aunt|uncle|niece|nephew|grandmother|grandfather|grandma|grandpa|grandson|'
             r'granddaughter|customer|client|patient|coworker|co-worker|colleague|boss|manager|supervisor|'
             r'employee|student|teacher|tutor|nanny|babysitter|caregiver|guest|applicant|candidate|recipient|'
             r'correspondent|contractor|plumber|electrician|resident|occupant|renter|buyer|seller)')
_MARK = r'[ \t"\x27*_|>\]]{0,30}'
_PERSON_VERB = (r'(?:lives?|lived|resides?|moved|was born|is my|is our|is a|is an|is the|can be reached|called|phoned|texted|emailed|'
                r'e-mailed|messaged|wrote|asked|said|says|told|mentioned|replied|turns|turned|prefers|needs|wants|'
                r'works|asks|and I|and my)')
_CUED_NAMES = (
    ('name-introduction-v2', re.compile(
        r'\b(?:my name is|name is|named|called|I am|I\x27m|I\u2019m|this is|it\x27s|I,)' + _S + r'{1,3}(' + _NAME_RUN + r')', re.I)),
    ('name-label-v1', re.compile(
        r'(?:\b(?:(?:first|last|middle|full|given|family|preferred|legal|maiden|sur|guest|patient|tenant|customer|'
        r'client|contact|employee|applicant)[ _\-]?)?name|(?<=_)name|\b(?:from|to|cc|attn|attention|signed|prepared by|'
        r'submitted by|' + _RELATION + r'))' + _MARK + r'[:=|>]' + _MARK + r'(?:\r?\n)?' + _MARK + r'(?!\w+' + _S + r'name\b)(' + _NAME_RUN + r')', re.I)),
    ('name-label-v1', re.compile(
        r'\b(?:first|last|given|family|full|middle)' + _S + r'name,?' + _S + r'{1,2}(' + _NAME_RUN + r')', re.I)),
    ('name-title-v1', re.compile(
        r'\b(?-i:Mr|Mrs|Ms|Mx|Miss|Dr|Prof|Professor|MR|MRS|MS|DR)\.?' + _S + r'{1,2}(' + _NAME_RUN + r')')),
    ('name-relation-v1', re.compile(
        r'\b' + _RELATION + r'(?:,|:|' + _S + r'(?:is|named|called))?' + _S + r'{1,2}(' + _NAME_RUN + r')', re.I)),
    ('name-greeting-v1', re.compile(
        r'\b(?:dear|hi|hello|hey|thanks|thank you|good morning|good afternoon|good evening),?' + _S + r'{1,2}(' + _NAME_RUN
        + r')(?=[ \t]*(?:[,!.:;\r\n\u2013\u2014\-]|$|and\b))', re.I)),
    ('name-signature-v1', re.compile(
        r'\b(?:regards|sincerely|thanks|thank you|best|cheers|love|yours truly|yours|warmly|respectfully|signed)[,!.]?[ \t]*(?:\r?\n){1,2}[ \t]*[\-\u2013\u2014]?[ \t]*('
        + _NAME_RUN + r')(?=[ \t]*(?:[\r\n,.|]|$))', re.I)),
    ('name-request-v1', re.compile(
        r'\b(?:ask|asked|tell|told|remind|call|email|text|phone|message|invite|thank|notify|contact|meet|help|'
        r'talk to|write to|reply to|behalf of|care of|c/o|for|with|by)'
        + _S + r'{1,2}(' + _NAME_RUN + r')', re.I)),
    ('name-verb-v1', re.compile(
        r'(?<![\w\x27\u2019])(' + _NAME_RUN + r')(?:,' + _S + r'who)?' + _S + r'{1,2}(?:also' + _S + r'|has' + _S + r'|just' + _S + r')?'
        + _PERSON_VERB + r'\b')),
    ('name-verb-v1', re.compile(
        r'(?<![\w\x27\u2019])(' + _NAME_RUN + r'),' + _S + r'(?:born|residing|living|who|whose|aged)\b')),
    ('name-possessive-v1', re.compile(
        r'(?<![\w\x27\u2019])(' + _NAME_RUN + r')(?:[\x27\u2019]s|(?<=s)[\x27\u2019])(?=' + _S + r'{1,2}\w)')),
)
# After these cues a lone "April" is read as a name and excluded words can be surnames.
_STRONG_CUES = frozenset(('name-introduction-v2', 'name-label-v1', 'name-title-v1',
                          'name-relation-v1', 'name-greeting-v1'))
# Informal lowercase names, only straight after an explicit self-introduction.
_LOWER_NAME = re.compile(r'\bmy name is' + _S + r'{1,3}(' + _WORD + r'(?:' + _S + _WORD + r')?)(?!\w)', re.I)
_SPACED_NAME = re.compile(r'(?<!\w)[A-Z](?:[ .\-][A-Za-z]){3,24}(?!\w)')


def _bare(word):
    return re.sub(r"['\u2019][sS]$", '', word)


def _is_name(word):
    return word[0].isupper() and _bare(word).casefold() not in _NON_NAMES


def _ends_name(text, word):
    """Return whether an excluded word can still be the surname that closes a name."""
    return (word.group()[0].isupper() and _bare(word.group()).casefold() in _ALSO_SURNAMES
            and not re.match(_S + r'{1,2}' + _CAP_WORD, text[word.end():]))


def _inside_name(text, word):
    """Return whether an excluded word can sit between two parts of one name."""
    if not word.group()[0].isupper() or word.group().casefold() not in _INNER_SURNAMES:
        return False
    following = re.match(_S + r'{1,2}(' + _CAP_WORD + r')', text[word.end():])
    return following is not None and _is_name(following.group(1))


def _trim_name(text, start, end, strong):
    """Cut a cued run at its first excluded word. Return None when no name is left."""
    members = []
    for word in _NAME_WORD.finditer(text, start, end):
        if not word.group()[0].isupper():
            continue
        if not _is_name(word.group()):
            if _inside_name(text, word) and (members or strong):
                members.append(word)
                continue
            # After a strong cue the last word before punctuation belongs to the name.
            if members and (_ends_name(text, word) or strong
                            and word.group().casefold() not in _COMPANY
                            and re.match(r'(?:[\x27\u2019]s)?' + _S + r'{0,3}(?:[.,;!?)\r\n]|$)', text[word.end():])):
                members.append(word)
            break
        members.append(word)
    if not members:
        return None
    if len(members) == 1 and _bare(members[0].group()).casefold() in _MONTH_NAMES and (
            not strong or re.match(r'\W{0,3}[0-9]', text[members[0].end():])):
        return None
    return start, members[-1].start() + len(_bare(members[-1].group()))


def _capital_runs(text):
    """Yield spans of two to four adjacent capitalized tokens that look like names."""
    words = list(_NAME_WORD.finditer(text))
    i = 0
    while i < len(words):
        if not _is_name(words[i].group()) and not (words[i].group() == 'He' and i + 1 < len(words)
                                                   and _is_name(words[i + 1].group())):
            i += 1
            continue
        members = [i]
        j = i + 1
        while j < len(words) and len(members) < 4:
            previous = words[members[-1]]
            initial = previous.end() - previous.start() == 1
            k = j
            while k < len(words) and k - j < 2 and re.fullmatch(_PARTICLE, words[k].group()):
                k += 1
            if k >= len(words):
                break
            closing = not _is_name(words[k].group()) and not _inside_name(text, words[k])
            if closing and not _ends_name(text, words[k]):
                break
            joint = text[previous.end():words[k].start()]
            if k > j:
                joint = re.sub(_WORD, '', joint)
            if not re.fullmatch((r'\.' + _S + r'{0,4}|' if initial else '') + _S + r'{1,4}', joint):
                break
            members.append(k)
            j = k + 1
            if closing:
                break
        last = members[-1]
        tokens = [_bare(words[m].group()).casefold() for m in members]
        following = words[last + 1].group().casefold() if last + 1 < len(words) else ''
        if (len(members) >= 2 and following not in _COMPANY and any(len(token) > 1 for token in tokens)
                and not all(token in _MONTH_NAMES for token in tokens)):
            yield words[i].start(), words[last].start() + len(_bare(words[last].group()))
        i = last + 1


def _name_proposals(text):
    """Return name proposals, most specific rule first."""
    cued, plain = [], [(a, b, 'name-capitals-v2') for a, b in _capital_runs(text)]
    for rule, pattern in _CUED_NAMES:
        for m in pattern.finditer(text):
            span = _trim_name(text, m.start(1), m.end(1), rule in _STRONG_CUES)
            if span is not None:
                cued.append((*span, rule))
    for m in _LOWER_NAME.finditer(text):
        words = list(_NAME_WORD.finditer(text, m.start(1), m.end(1)))
        if not words[0].group()[0].isupper() and words[0].group() not in _NON_NAMES:
            last = words[-1] if words[-1].group() not in _NON_NAMES else words[0]
            cued.append((words[0].start(), last.end(), 'name-introduction-v2'))
    for m in _SPACED_NAME.finditer(text):
        cued.append((m.start(), m.end(), 'name-spaced-v1'))
    # Once a cue marks a name, its parts are proposals everywhere else in the prompt.
    parts = set()
    for start, end, _ in cued:
        full = next(((a, b) for a, b, _ in plain if a <= start < b), (start, end))
        parts.update(_bare(w.group()) for w in _NAME_WORD.finditer(text, full[0], max(end, full[1]))
                     if len(w.group()) > 2 and _is_name(w.group())
                     and _bare(w.group()).casefold() not in _MONTH_NAMES)
    repeats = [(w.start(), w.start() + len(_bare(w.group())), 'name-repeat-v1')
               for w in _NAME_WORD.finditer(text) if _bare(w.group()) in parts]
    return cued + plain + repeats


_FOLD = {code: chr(code - 0xFEE0) for code in range(0xFF01, 0xFF5F)}
_INVISIBLE = frozenset('\u00ad\u200b\u200c\u200d\u2060\ufeff')


def _fold(text):
    """Return matching text plus the original index of each kept code point.

    Full-width ASCII becomes ASCII and invisible characters are dropped, so they
    cannot split an identifier.
    """
    kept = [i for i, char in enumerate(text) if char not in _INVISIBLE]
    return ''.join(text[i] for i in kept).translate(_FOLD), kept


def _cut_phone(text, start, end):
    """Drop trailing groups that are too many for one number, such as a date after it.

    The whole match stays when no cut leaves a plausible number.
    """
    def digits(stop):
        found = re.sub(r'\(0\)|\D', '', text[start:stop])
        return found[2:] if found.startswith('00') else found

    whole = digits(end)
    code = next((whole[:n] for n in (2, 3) if whole[:n] in _NATIONAL_DIGITS), None)
    most = len(code) + _NATIONAL_DIGITS[code] if code else 13
    least = most - 1 if code else 10
    cuts = [m.start() for m in re.finditer(r'(?<=[0-9)])[^0-9()]+', text[start:end])]
    # A line break or spaced dash ends a number that is already long enough. For a listed
    # country it does so only when words follow: "+64 3 123 4567\n12 Main Street".
    if not code or re.match(_S + r'{1,2}[A-Za-z]', text[end:]):
        for cut in cuts:
            if (re.match(r'[ \t]?\r?\n|' + _S + r'[' + _HYPHEN + r']' + _S, text[start + cut:end])
                    and len(digits(start + cut)) >= 10):
                return start + cut
    if len(whole) <= most or re.search('[a-z#]', text[start:end], re.I):
        return end
    return max((start + cut for cut in cuts if least <= len(digits(start + cut)) <= most), default=end)


def scan(text: str) -> tuple[Candidate, ...]:
    """Return ordered, distinct proposals without assigning actions or logging text.

    Raises a sanitized ContractError for invalid UTF-8 text or >1,200 code points.
    Unsupported formats may be missed; an empty tuple is not a safety verdict.
    """
    _utf8(text, 'text')
    _require(len(text) <= MAX_INPUT_CHARS, 'input length')
    text, kept = _fold(text)
    found = {}  # The first rule in table order names a span that several rules match.
    for rule, pattern in _EMAIL_PATTERNS:
        for m in pattern.finditer(text):
            found.setdefault((m.start(), m.end(), 'EMAIL'), rule)
    for category, table in (('PHONE', _PHONE_PATTERNS), ('DOB', _DATE_PATTERNS),
                            ('HOME_ADDRESS', _ADDRESS_PATTERNS)):
        for rule, group, pattern in table:
            for m in pattern.finditer(text):
                start, end = m.span(group)
                if rule == 'phone-local-v1' and not _PHONE_CUE.search(text, max(0, start - 60), start):
                    continue
                if (rule == 'date-short-ambiguous-v1'
                        and not _NEAR_BIRTH.search(text, max(0, start - 80), end + 80)):
                    continue
                if (rule == 'address-street-v2' and _EVERYDAY_SUFFIX.search(m.group())
                        and not _NEAR_HOME.search(text, max(0, start - 60), start)):
                    continue
                if rule == 'phone-international-v1':
                    end = _cut_phone(text, start, end)
                found.setdefault((start, end, category), rule)
    for start, end, rule in _name_proposals(text):
        found.setdefault((start, end, 'PERSON'), rule)
    proposals = [(*span, rule) for span, rule in found.items()]

    # Prefer complete spans over contained variants in the same category.
    # Name-like street/locality tokens are already represented by the address.
    selected = []
    for item in sorted(proposals, key=lambda p: (p[0], -p[1], p[2], p[3])):
        start, end, category, rule = item
        if any(a <= start and end <= b and (cat == category or
               (category == 'PERSON' and cat in ('HOME_ADDRESS', 'EMAIL')))
               for a, b, cat, _ in proposals if (a, b, cat, _) != item
               and (a < start or end < b or cat != category)):
            continue
        selected.append(item)
    selected.sort(key=lambda p: (p[0], p[1], p[2]))
    return tuple(Candidate(f'c{i}', kept[a], kept[b - 1] + 1, cat, f'{SCANNER_REVISION}/{rule}')
                 for i, (a, b, cat, rule) in enumerate(selected, 1))
