import abc
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple


@dataclass
class ConnectorStatus:
    is_connected: bool = False
    is_authenticated: bool = False
    last_sync: Optional[float] = None  # unix timestamp
    last_attempt: Optional[float] = None
    error: Optional[str] = None
    retry_count: int = 0
    rate_limit_reset: Optional[float] = None


@dataclass
class FetchedOpportunity:
    id: str
    title: str
    company: str
    company_website: Optional[str]
    description: Optional[str]
    required_skills: Optional[List[str]]
    preferred_skills: Optional[List[str]]
    education_requirements: Optional[str]
    experience_requirements: Optional[str]
    location: str
    work_mode: str
    employment_type: str
    salary_range: Optional[str]
    posted_date: Optional[str]
    last_verified_date: Optional[str]
    application_deadline: Optional[str]
    source_platform: str
    original_application_url: str
    eligibility_status: str = "eligible"
    freshness_status: str = "fresh"
    is_duplicate: bool = False
    match_score: Optional[int] = None
    match_explanation: Optional[str] = None


class Connector(abc.ABC):
    """Abstract base class for all opportunity source connectors."""

    name: str
    kind: str  # public, api, email, partner
    status: ConnectorStatus

    def __init__(self):
        self.status = ConnectorStatus()

    @abc.abstractmethod
    async def connect(self, **credentials) -> Tuple[bool, str]:
        """Establish connection with the source.
        Returns (success, message).
        """

    @abc.abstractmethod
    async def disconnect(self) -> Tuple[bool, str]:
        """Terminate connection with the source.
        Returns (success, message).
        """

    @abc.abstractmethod
    async def fetch_opportunities(self, **filters) -> Tuple[List[FetchedOpportunity], str]:
        """Fetch opportunities from the source.
        Returns (list of opportunities, human-readable summary).
        """

    @abc.abstractmethod
    def normalize_config(self, user_input: Dict[str, Any]) -> Dict[str, Any]:
        """Normalize and validate user-provided configuration.
        Returns cleaned config dict or raises ValueError.
        """

    @property
    @abc.abstractmethod
    def display_name(self) -> str:
        """Human-readable name for UI display."""
        pass

    def can_fetch(self) -> bool:
        """Check if the connector is in a state that allows fetching."""
        return self.status.is_connected and self.status.is_authenticated

    def record_sync(self, success: bool, error: Optional[str] = None):
        """Update sync metadata after a fetch attempt."""
        now = time.time()
        self.status.last_attempt = now
        if error:
            self.status.error = error
            self.status.retry_count += 1
        elif success:
            self.status.last_sync = now
            self.status.error = None
            self.status.retry_count = 0


class ConnectorFactory:
    """Registry for connector implementations."""

    _registry: Dict[str, type] = {}

    @classmethod
    def register(cls, name: str):
        def wrapper(connector_class: type):
            if not issubclass(connector_class, Connector):
                raise TypeError("Registered connectors must inherit from Connector")
            cls._registry[name] = connector_class
            return connector_class

        return wrapper

    @classmethod
    def get(cls, name: str) -> type:
        if name not in cls._registry:
            raise ValueError(f"Unknown connector: {name}")
        return cls._registry[name]

    @classmethod
    def list_registered(cls) -> List[str]:
        return sorted(cls._registry.keys())

    @classmethod
    async def create(cls, name: str, **credentials) -> Optional[Connector]:
        connector_class = cls.get(name)
        instance = connector_class()
        success, message = await instance.connect(**credentials)
        if success:
            instance.status.is_connected = True
        else:
            instance.status.error = message
        return instance if success else None
