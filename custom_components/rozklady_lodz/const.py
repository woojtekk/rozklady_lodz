DOMAIN = "rozklady_lodz"
PLATFORMS = ["sensor", "button"]

CONF_STOP_NUMBER = "stop_number"
CONF_LINES = "lines"
CONF_NAME = "name"
CONF_SCAN_INTERVAL = "scan_interval"
CONF_ONLY_TRAMS = "only_trams"

# Default prefix that appears in entity names
DEFAULT_NAME = "Rozklady Lodz"
DEFAULT_SCAN_INTERVAL = 30  # seconds
DEFAULT_ONLY_TRAMS = False

API_URL = "http://rozklady.lodz.pl/Home/GetTimetableReal"

# The server answers HTTP 500 to requests whose User-Agent contains
# "HomeAssistant", so identify the client by the integration name only.
USER_AGENT = "rozklady_lodz"

# All stops share one request queue: requests are sent one at a time with at
# least this many seconds between them, instead of all at once.
MIN_REQUEST_GAP = 1.0
