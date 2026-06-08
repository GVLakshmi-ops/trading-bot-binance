"""
Binance Futures Testnet REST client.

Handles:
  - HMAC-SHA256 request signing
  - HTTP session management with retries
  - Raw API calls (GET/POST)
  - Structured error parsing
"""

import hashlib
import hmac
import time
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from bot.logging_config import get_logger

logger = get_logger("client")

TESTNET_BASE_URL = "https://testnet.binancefuture.com"
DEFAULT_TIMEOUT = 10  # seconds
MAX_RETRIES = 3


class BinanceAPIError(Exception):
    """Raised when the Binance API returns a non-2xx response or error payload."""

    def __init__(self, code: int, message: str, http_status: Optional[int] = None):
        self.code = code
        self.message = message
        self.http_status = http_status
        super().__init__(f"Binance API error {code}: {message}")


class BinanceNetworkError(Exception):
    """Raised on network-level failures (timeouts, connection errors)."""


class BinanceFuturesClient:
    """
    Thin wrapper around the Binance USDT-M Futures Testnet REST API.

    Usage::

        client = BinanceFuturesClient(api_key="...", api_secret="...")
        resp = client.post("/fapi/v1/order", params={...})
    """

    def __init__(
        self,
        api_key: str,
        api_secret: str,
        base_url: str = TESTNET_BASE_URL,
        timeout: int = DEFAULT_TIMEOUT,
    ):
        if not api_key or not api_secret:
            raise ValueError("API key and secret must not be empty.")

        self.api_key = api_key
        self.api_secret = api_secret.encode()  # bytes for HMAC
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

        self._session = self._build_session()
        logger.info("BinanceFuturesClient initialised (base_url=%s)", self.base_url)

    # ------------------------------------------------------------------
    # Session setup
    # ------------------------------------------------------------------

    def _build_session(self) -> requests.Session:
        session = requests.Session()
        session.headers.update(
            {
                "X-MBX-APIKEY": self.api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            }
        )
        retry = Retry(
            total=MAX_RETRIES,
            backoff_factor=0.5,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET", "POST", "DELETE"],
        )
        adapter = HTTPAdapter(max_retries=retry)
        session.mount("https://", adapter)
        session.mount("http://", adapter)
        return session

    # ------------------------------------------------------------------
    # Signing
    # ------------------------------------------------------------------

    def _sign(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Add a timestamp and HMAC-SHA256 signature to the params dict."""
        params["timestamp"] = int(time.time() * 1000)
        query_string = urlencode(params)
        signature = hmac.new(self.api_secret, query_string.encode(), hashlib.sha256).hexdigest()
        params["signature"] = signature
        return params

    # ------------------------------------------------------------------
    # HTTP helpers
    # ------------------------------------------------------------------

    def _handle_response(self, response: requests.Response) -> Dict[str, Any]:
        """Parse the response and raise structured errors when needed."""
        logger.debug("HTTP %s %s → status=%s", response.request.method, response.url, response.status_code)

        try:
            data = response.json()
        except ValueError:
            logger.error("Non-JSON response body: %s", response.text[:500])
            response.raise_for_status()
            return {}

        logger.debug("Response body: %s", data)

        # Binance error responses carry a 'code' (negative int) and 'msg'
        if isinstance(data, dict) and "code" in data and data["code"] != 200:
            raise BinanceAPIError(
                code=data.get("code", -1),
                message=data.get("msg", "Unknown error"),
                http_status=response.status_code,
            )

        if not response.ok:
            raise BinanceAPIError(
                code=response.status_code,
                message=response.text[:200],
                http_status=response.status_code,
            )

        return data

    def get(self, path: str, params: Optional[Dict[str, Any]] = None, signed: bool = False) -> Dict[str, Any]:
        """Perform a signed or unsigned GET request."""
        params = params or {}
        if signed:
            params = self._sign(params)

        url = f"{self.base_url}{path}"
        logger.debug("GET %s params=%s", url, {k: v for k, v in params.items() if k != "signature"})

        try:
            response = self._session.get(url, params=params, timeout=self.timeout)
        except requests.exceptions.Timeout as exc:
            logger.error("Request timed out: %s", exc)
            raise BinanceNetworkError(f"Request timed out after {self.timeout}s.") from exc
        except requests.exceptions.ConnectionError as exc:
            logger.error("Connection error: %s", exc)
            raise BinanceNetworkError("Connection failed. Check your network / testnet status.") from exc

        return self._handle_response(response)

    def post(self, path: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Perform a signed POST request (all trading endpoints require signing)."""
        params = params or {}
        params = self._sign(params)

        url = f"{self.base_url}{path}"
        logger.debug("POST %s params=%s", url, {k: v for k, v in params.items() if k not in ("signature", "timestamp")})

        try:
            response = self._session.post(url, data=params, timeout=self.timeout)
        except requests.exceptions.Timeout as exc:
            logger.error("Request timed out: %s", exc)
            raise BinanceNetworkError(f"Request timed out after {self.timeout}s.") from exc
        except requests.exceptions.ConnectionError as exc:
            logger.error("Connection error: %s", exc)
            raise BinanceNetworkError("Connection failed. Check your network / testnet status.") from exc

        return self._handle_response(response)

    # ------------------------------------------------------------------
    # Convenience: exchange info / connectivity check
    # ------------------------------------------------------------------

    def ping(self) -> bool:
        """Return True if the testnet is reachable."""
        try:
            self.get("/fapi/v1/ping")
            logger.info("Ping successful.")
            return True
        except Exception as exc:
            logger.warning("Ping failed: %s", exc)
            return False

    def get_server_time(self) -> int:
        """Return server time in milliseconds."""
        data = self.get("/fapi/v1/time")
        return data["serverTime"]
