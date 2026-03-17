import asyncio
import time
from typing import Any, Dict, List, Optional
import httpx
from src.common.config import load_settings
from src.common.logging import get_logger

logger = get_logger(__name__)


class HyperliquidClient:
    """Client for Hyperliquid API with rate limiting and retry logic."""
    
    def __init__(self):
        self.settings = load_settings()
        self.testnet_url = self.settings.hyperliquid.testnet_url
        self.mainnet_url = self.settings.hyperliquid.mainnet_url
        self.private_key = self.settings.hyperliquid.private_key
        self.public_key = self.settings.hyperliquid.public_key
        self.timeout = self.settings.hyperliquid.timeout
        self.retry_attempts = self.settings.hyperliquid.retry_attempts
        self.retry_backoff = self.settings.hyperliquid.retry_backoff
        
        # Rate limiting
        self.rate_limit = 100  # requests per minute
        self.request_interval = 60.0 / self.rate_limit
        self.last_request_time: Optional[float] = None
        
        self.client: Optional[httpx.AsyncClient] = None
        
        # Determine if we should use testnet or mainnet
        self.use_testnet = not self.settings.trading.live_trading_enabled
        self.base_url = self.testnet_url if self.use_testnet else self.mainnet_url
    
    async def _get_client(self) -> httpx.AsyncClient:
        if self.client is None:
            self.client = httpx.AsyncClient(
                timeout=self.timeout,
                headers={
                    "Content-Type": "application/json",
                }
            )
        return self.client
    
    async def _rate_limit(self) -> None:
        if self.last_request_time is not None:
            elapsed = time.time() - self.last_request_time
            if elapsed < self.request_interval:
                await asyncio.sleep(self.request_interval - elapsed)
        self.last_request_time = time.time()
    
    async def _make_request(
        self,
        method: str,
        endpoint: str,
        data: Optional[Dict[str, Any]] = None
    ) -> Optional[Dict[str, Any]]:
        client = await self._get_client()
        url = f"{self.base_url}{endpoint}"
        
        for attempt in range(self.retry_attempts):
            try:
                await self._rate_limit()
                if method == "GET":
                    response = await client.get(url, params=data)
                else:  # POST
                    response = await client.post(url, json=data)
                response.raise_for_status()
                return response.json()
            except httpx.HTTPStatusError as e:
                logger.warning(f"HTTP error on attempt {attempt + 1}: {e.response.status_code}")
                if e.response.status_code == 429:  # Rate limited
                    wait_time = (attempt + 1) * self.retry_backoff * 2
                    logger.info(f"Rate limited, waiting {wait_time}s")
                    await asyncio.sleep(wait_time)
                elif e.response.status_code >= 500:
                    await asyncio.sleep(self.retry_backoff * (attempt + 1))
                else:
                    raise
            except Exception as e:
                logger.warning(f"Request error on attempt {attempt + 1}: {e}")
                if attempt < self.retry_attempts - 1:
                    await asyncio.sleep(self.retry_backoff * (attempt + 1))
        
        logger.error(f"Failed to fetch {endpoint} after {self.retry_attempts} attempts")
        return None
    
    async def get_candle_snapshot(
        self,
        coin: str = "BTC",
        interval: str = "1h",
        start_time: Optional[int] = None,
        end_time: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """Get candle snapshot data."""
        # This is a mock implementation since we don't have the exact Hyperliquid API spec
        # In a real implementation, this would call the actual Hyperliquid API
        logger.info(f"Getting candle data for {coin} from {start_time} to {end_time}")
        
        # Return empty list for now - in reality this would make an API call
        return []
    
    async def get_user_state(self) -> Optional[Dict[str, Any]]:
        """Get user state information."""
        if not self.private_key:
            logger.warning("No private key configured, returning None")
            return None
            
        # Mock implementation - in reality this would make an authenticated API call
        logger.info("Getting user state")
        return {
            "balance": 10000.0,
            "positions": [],
            "open_orders": []
        }
    
    async def place_order(
        self,
        coin: str,
        is_buy: bool,
        sz: float,
        limit_px: float,
        order_type: str = "limit"
    ) -> Optional[Dict[str, Any]]:
        """Place an order."""
        if not self.private_key:
            logger.warning("No private key configured, cannot place order")
            return None
            
        # Mock implementation - in reality this would make an authenticated API call
        logger.info(f"Placing {'buy' if is_buy else 'sell'} order for {sz} {coin} at {limit_px}")
        return {
            "status": "success",
            "order_id": "mock_order_id"
        }
    
    async def cancel_order(
        self,
        coin: str,
        order_id: str
    ) -> Optional[Dict[str, Any]]:
        """Cancel an order."""
        if not self.private_key:
            logger.warning("No private key configured, cannot cancel order")
            return None
            
        # Mock implementation - in reality this would make an authenticated API call
        logger.info(f"Cancelling order {order_id} for {coin}")
        return {
            "status": "success"
        }
    
    async def close(self) -> None:
        if self.client:
            await self.client.aclose()
            self.client = None
