import asyncio
import aiohttp
import logging
import hashlib
from datetime import datetime
from typing import Optional, Dict, List, Any

logger = logging.getLogger(__name__)


class MeeshoApiError(Exception):
    pass


class MeeshoApiClient:

    def __init__(
        self, 
        merchant_id: str, 
        secret_key: str,
        timeout: int = 30,
        use_production: bool = False
    ):
        self.merchant_id = merchant_id
        self.secret_key = secret_key
        self.timeout = timeout
        
        if use_production:
            self.base_url = "https://merchant.meesho.com"
        else:
            self.base_url = "https://merchant.meeshotest.in"
            
        self.session: Optional[aiohttp.ClientSession] = None

    async def __aenter__(self):
        self.session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=self.timeout)
        )
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()

    def _generate_security_token(self, timestamp: str) -> str:
        combined = f"{self.secret_key}{timestamp}"
        return hashlib.sha256(combined.encode()).hexdigest()

    def _get_auth_headers(self) -> Dict[str, str]:
        timestamp = str(int(datetime.utcnow().timestamp()))
        security_token = self._generate_security_token(timestamp)
        
        return {
            "merchant": self.merchant_id,
            "security": security_token,
            "timestamp": timestamp
        }

    async def _make_request(
        self, 
        method: str, 
        endpoint: str, 
        params: Optional[Dict] = None,
        json_data: Optional[Dict] = None
    ) -> Dict[str, Any]:
        if not self.session:
            raise MeeshoApiError("Session not initialized. Use async context manager.")

        url = f"{self.base_url}{endpoint}"
        headers = self._get_auth_headers()

        try:
            async with self.session.request(
                method=method,
                url=url,
                headers=headers,
                params=params,
                json=json_data
            ) as response:

                logger.debug(f"Meesho API {method} {url} - Status: {response.status}")

                if response.status == 429:
                    retry_after = response.headers.get('Retry-After', '60')
                    raise MeeshoApiError(f"Rate limited. Retry after {retry_after} seconds")

                try:
                    data = await response.json()
                except aiohttp.ContentTypeError:
                    data = {"text": await response.text()}

                if response.status >= 400:
                    logger.error(f"Meesho API error - Status: {response.status}, URL: {url}, Response: {data}")
                    error_msg = data.get('message', f"HTTP {response.status}")
                    raise MeeshoApiError(f"API error: {error_msg}")

                return data

        except aiohttp.ClientError as e:
            raise MeeshoApiError(f"Network error: {str(e)}")
        except asyncio.TimeoutError:
            raise MeeshoApiError(f"Request timeout after {self.timeout} seconds")

    async def get_supplier_info(self) -> Dict[str, Any]:
        try:
            data = await self._make_request("GET", "/api/v1/supplier/info")

            if not data or not isinstance(data, dict):
                logger.error(f"Invalid response type or empty response. Received: {data}")
                raise MeeshoApiError("Invalid supplier data returned")

            logger.debug(f"Raw API response structure: {data}")

            actual_data = data
            wrapper_keys = ["data", "response", "result", "payload"]
            
            for key in wrapper_keys:
                if key in data and isinstance(data[key], dict):
                    actual_data = data[key]
                    logger.debug(f"Found data nested in '{key}' key")
                    break
            
            if not isinstance(actual_data, dict):
                logger.error(f"Invalid data structure after unwrapping. Expected dict, got: {type(actual_data)}")
                raise MeeshoApiError("Invalid supplier data returned")

            supplier_info = {
                "supplierId": actual_data.get("supplier_id") or actual_data.get("id"),
                "supplierName": actual_data.get("supplier_name") or actual_data.get("name") or "Unknown Supplier",
                "gstin": actual_data.get("gstin") or actual_data.get("GSTIN"),
                "pan": actual_data.get("pan") or actual_data.get("PAN"),
                "facilityId": actual_data.get("facility_id"),
                "address": actual_data.get("address") or actual_data.get("business_address"),
                "phone": actual_data.get("phone") or actual_data.get("contact_number"),
                "email": actual_data.get("email")
            }

            logger.debug(f"Extracted supplier info: {supplier_info}")
            return supplier_info

        except MeeshoApiError:
            raise
        except Exception as e:
            raise MeeshoApiError(f"Failed to get supplier info: {str(e)}")

    async def get_products(self, limit: int = 200, offset: int = 0) -> List[Dict[str, Any]]:
        try:
            params = {"limit": limit, "offset": offset}
            data = await self._make_request("GET", "/api/v1/products", params=params)
            
            products = data.get("products", []) if isinstance(data, dict) else []
            return products

        except MeeshoApiError:
            raise
        except Exception as e:
            raise MeeshoApiError(f"Failed to get products: {str(e)}")

    async def get_orders(self, limit: int = 200, offset: int = 0) -> List[Dict[str, Any]]:
        try:
            params = {"limit": limit, "offset": offset}
            data = await self._make_request("GET", "/api/v1/orders", params=params)
            
            orders = data.get("orders", []) if isinstance(data, dict) else []
            return orders

        except MeeshoApiError:
            raise
        except Exception as e:
            raise MeeshoApiError(f"Failed to get orders: {str(e)}")

    async def update_inventory(self, vskus: List[Dict[str, Any]]) -> Dict[str, Any]:
        try:
            json_data = {"vskus": vskus}
            data = await self._make_request(
                "POST", 
                "/api/v1/product-variations/vskus/bulk-update-inventory",
                json_data=json_data
            )
            
            return data

        except MeeshoApiError:
            raise
        except Exception as e:
            raise MeeshoApiError(f"Failed to update inventory: {str(e)}")

    async def get_job_status(self, job_id: str) -> Dict[str, Any]:
        try:
            data = await self._make_request("GET", f"/api/v1/jobs/{job_id}")
            return data

        except MeeshoApiError:
            raise
        except Exception as e:
            raise MeeshoApiError(f"Failed to get job status: {str(e)}")

    async def get_job_report(self, job_id: str) -> str:
        try:
            data = await self._make_request("GET", f"/api/v1/jobs/{job_id}/report")
            
            if isinstance(data, dict):
                return data.get("text", "")
            return str(data)

        except MeeshoApiError:
            raise
        except Exception as e:
            raise MeeshoApiError(f"Failed to get job report: {str(e)}")
