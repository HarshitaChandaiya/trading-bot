"""
Binance Futures Testnet REST client.

Handles request signing, HTTP communication, and structured error reporting.
All public methods return the parsed JSON response dict on success or raise
BinanceAPIError / NetworkError on failure.
"""

import hashlib
import hmac
import logging
import time
from decimal import Decimal
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import requests
from requests.exceptions import ConnectionError, ReadTimeout, RequestException

logger = logging.getLogger("trading_bot.client")

TESTNET_BASE_URL = "https://testnet.binancefuture.com"
DEFAULT_TIMEOUT = 10  # seconds


class BinanceAPIError(Exception):
    """Raised when the Binance API returns an error response."""

    def __init__(self, code: int, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(f"Binance API error {code}: {message}")


class NetworkError(Exception):
    """Raised when a network-level failure occurs."""


class BinanceClient:
    """
    Lightweight Binance Futures Testnet REST client.

    Args:
        api_key:    Your Binance Futures Testnet API key.
        api_secret: Your Binance Futures Testnet API secret.
        base_url:   Override the default testnet base URL (useful for tests).
        timeout:    HTTP request timeout in seconds.
    """

    def __init__(
        self,
        api_key: str,
        api_secret: str,
        base_url: str = TESTNET_BASE_URL,
        timeout: int = DEFAULT_TIMEOUT,
    ) -> None:
        if not api_key or not api_secret:
            raise ValueError("api_key and api_secret must not be empty.")
        self._api_key = api_key
        self._api_secret = api_secret
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout
        self._session = requests.Session()
        self._session.headers.update(
            {
                "X-MBX-APIKEY": self._api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            }
        )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: Decimal,
        price: Optional[Decimal] = None,
        time_in_force: str = "GTC",
        stop_price: Optional[Decimal] = None,
    ) -> Dict[str, Any]:
        """
        Place a futures order.

        Args:
            symbol:        e.g. 'BTCUSDT'
            side:          'BUY' or 'SELL'
            order_type:    'MARKET', 'LIMIT', or 'STOP_MARKET'
            quantity:      Order quantity (Decimal for precision).
            price:         Limit price (required for LIMIT orders).
            time_in_force: 'GTC', 'IOC', 'FOK' (used for LIMIT orders).
            stop_price:    Stop trigger price (required for STOP_MARKET).

        Returns:
            Parsed JSON response from Binance.

        Raises:
            BinanceAPIError: If the API returns an error.
            NetworkError:    On connectivity problems.
        """
        params: Dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": str(quantity),
        }

        if order_type == "LIMIT":
            if price is None:
                raise ValueError("price is required for LIMIT orders.")
            params["price"] = str(price)
            params["timeInForce"] = time_in_force

        if order_type == "STOP_MARKET":
            if stop_price is None:
                raise ValueError("stop_price is required for STOP_MARKET orders.")
            params["stopPrice"] = str(stop_price)

        logger.info(
            "Placing %s %s order | symbol=%s quantity=%s price=%s",
            side,
            order_type,
            symbol,
            quantity,
            price or stop_price or "N/A",
        )
        logger.debug("Request params: %s", params)

        response = self._signed_post("/fapi/v1/order", params)

        logger.info(
            "Order placed successfully | orderId=%s status=%s",
            response.get("orderId"),
            response.get("status"),
        )
        logger.debug("Full response: %s", response)
        return response

    def get_account_info(self) -> Dict[str, Any]:
        """Return futures account information (balances, positions)."""
        return self._signed_get("/fapi/v2/account", {})

    def get_exchange_info(self, symbol: Optional[str] = None) -> Dict[str, Any]:
        """Return exchange / symbol trading rules."""
        params = {}
        if symbol:
            params["symbol"] = symbol
        return self._get("/fapi/v1/exchangeInfo", params)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _signed_post(self, path: str, params: Dict[str, Any]) -> Dict[str, Any]:
        params = self._add_signature(params)
        url = f"{self._base_url}{path}"
        logger.debug("POST %s params=%s", url, {k: v for k, v in params.items() if k != "signature"})
        try:
            resp = self._session.post(url, data=params, timeout=self._timeout)
        except (ConnectionError, ReadTimeout) as exc:
            logger.error("Network error on POST %s: %s", path, exc)
            raise NetworkError(f"Network error contacting Binance: {exc}") from exc
        except RequestException as exc:
            logger.error("HTTP error on POST %s: %s", path, exc)
            raise NetworkError(f"HTTP request failed: {exc}") from exc
        return self._handle_response(resp)

    def _signed_get(self, path: str, params: Dict[str, Any]) -> Dict[str, Any]:
        params = self._add_signature(params)
        url = f"{self._base_url}{path}"
        logger.debug("GET %s", url)
        try:
            resp = self._session.get(url, params=params, timeout=self._timeout)
        except (ConnectionError, ReadTimeout) as exc:
            logger.error("Network error on GET %s: %s", path, exc)
            raise NetworkError(f"Network error contacting Binance: {exc}") from exc
        except RequestException as exc:
            logger.error("HTTP error on GET %s: %s", path, exc)
            raise NetworkError(f"HTTP request failed: {exc}") from exc
        return self._handle_response(resp)

    def _get(self, path: str, params: Dict[str, Any]) -> Dict[str, Any]:
        url = f"{self._base_url}{path}"
        logger.debug("GET %s params=%s", url, params)
        try:
            resp = self._session.get(url, params=params, timeout=self._timeout)
        except (ConnectionError, ReadTimeout) as exc:
            raise NetworkError(f"Network error: {exc}") from exc
        return self._handle_response(resp)

    def _add_signature(self, params: Dict[str, Any]) -> Dict[str, Any]:
        params["timestamp"] = int(time.time() * 1000)
        query_string = urlencode(params)
        signature = hmac.new(
            self._api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params

    @staticmethod
    def _handle_response(resp: requests.Response) -> Dict[str, Any]:
        """Parse response, raising BinanceAPIError on non-2xx status."""
        try:
            data = resp.json()
        except ValueError:
            logger.error("Non-JSON response (status %s): %s", resp.status_code, resp.text[:200])
            raise BinanceAPIError(-1, f"Non-JSON response: {resp.text[:200]}")

        if not resp.ok:
            code = data.get("code", resp.status_code)
            msg = data.get("msg", resp.text)
            logger.error("API error | code=%s msg=%s", code, msg)
            raise BinanceAPIError(code, msg)

        return data
