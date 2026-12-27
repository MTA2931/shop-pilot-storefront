from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_session import Session
from flask_wtf.csrf import CSRFProtect

csrf = CSRFProtect()

server_session = Session()

limiter = Limiter(
    key_func=get_remote_address,
    default_limits=[],
)