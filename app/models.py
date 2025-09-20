"""Data models for cryptocurrency trading bot backend."""

from sqlmodel import SQLModel, Field, Relationship, JSON, Column
from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional, List, Dict, Any
from enum import Enum


# Enums for type safety
class OrderType(str, Enum):
    MARKET = "market"
    LIMIT = "limit"
    STOP_LOSS = "stop_loss"
    TAKE_PROFIT = "take_profit"


class OrderSide(str, Enum):
    BUY = "buy"
    SELL = "sell"


class OrderStatus(str, Enum):
    PENDING = "pending"
    OPEN = "open"
    PARTIALLY_FILLED = "partially_filled"
    FILLED = "filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"


class StrategyStatus(str, Enum):
    INACTIVE = "inactive"
    ACTIVE = "active"
    PAUSED = "paused"
    ERROR = "error"


class BotStatus(str, Enum):
    OFFLINE = "offline"
    ONLINE = "online"
    ERROR = "error"
    MAINTENANCE = "maintenance"


class TradeType(str, Enum):
    ENTRY = "entry"
    EXIT = "exit"
    STOP_LOSS = "stop_loss"
    TAKE_PROFIT = "take_profit"


# Persistent models (stored in database)
class Exchange(SQLModel, table=True):
    """Exchange configuration and credentials."""

    __tablename__ = "exchanges"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(max_length=100, unique=True)
    api_key: str = Field(max_length=255)
    api_secret: str = Field(max_length=255)  # Should be encrypted in production
    sandbox_mode: bool = Field(default=True)
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    # Configuration specific to each exchange
    config: Dict[str, Any] = Field(default={}, sa_column=Column(JSON))

    # Relationships
    strategies: List["Strategy"] = Relationship(back_populates="exchange")
    orders: List["Order"] = Relationship(back_populates="exchange")


class Strategy(SQLModel, table=True):
    """Trading strategy definitions."""

    __tablename__ = "strategies"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(max_length=100)
    description: str = Field(max_length=500, default="")
    status: StrategyStatus = Field(default=StrategyStatus.INACTIVE)

    # Strategy parameters
    symbol: str = Field(max_length=20)  # e.g., "BTCUSDT"
    base_currency: str = Field(max_length=10)  # e.g., "BTC"
    quote_currency: str = Field(max_length=10)  # e.g., "USDT"

    # Trading parameters
    max_position_size: Decimal = Field(default=Decimal("0"), decimal_places=8)
    min_order_size: Decimal = Field(default=Decimal("0"), decimal_places=8)

    # Risk management
    stop_loss_percentage: Decimal = Field(decimal_places=4)  # Mandatory stop-loss
    max_daily_loss: Decimal = Field(decimal_places=8)  # Maximum daily loss limit
    max_total_loss: Decimal = Field(decimal_places=8)  # Maximum total loss limit

    # Strategy logic configuration
    strategy_config: Dict[str, Any] = Field(default={}, sa_column=Column(JSON))

    # Foreign keys
    exchange_id: int = Field(foreign_key="exchanges.id")

    # Timestamps
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    started_at: Optional[datetime] = Field(default=None)
    stopped_at: Optional[datetime] = Field(default=None)

    # Relationships
    exchange: Exchange = Relationship(back_populates="strategies")
    orders: List["Order"] = Relationship(back_populates="strategy")
    trades: List["Trade"] = Relationship(back_populates="strategy")
    positions: List["Position"] = Relationship(back_populates="strategy")


class Order(SQLModel, table=True):
    """Trading orders (buy/sell)."""

    __tablename__ = "orders"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    exchange_order_id: Optional[str] = Field(max_length=100, default=None)  # External exchange order ID

    # Order details
    symbol: str = Field(max_length=20)
    side: OrderSide
    order_type: OrderType
    status: OrderStatus = Field(default=OrderStatus.PENDING)

    # Quantities and prices
    quantity: Decimal = Field(decimal_places=8)
    filled_quantity: Decimal = Field(default=Decimal("0"), decimal_places=8)
    price: Optional[Decimal] = Field(default=None, decimal_places=8)  # None for market orders
    average_fill_price: Optional[Decimal] = Field(default=None, decimal_places=8)

    # Stop loss / Take profit specific
    stop_price: Optional[Decimal] = Field(default=None, decimal_places=8)
    trigger_price: Optional[Decimal] = Field(default=None, decimal_places=8)

    # Fees
    commission: Decimal = Field(default=Decimal("0"), decimal_places=8)
    commission_asset: Optional[str] = Field(max_length=10, default=None)

    # Metadata
    client_order_id: Optional[str] = Field(max_length=100, default=None)
    error_message: Optional[str] = Field(max_length=500, default=None)

    # Foreign keys
    strategy_id: int = Field(foreign_key="strategies.id")
    exchange_id: int = Field(foreign_key="exchanges.id")

    # Timestamps
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    filled_at: Optional[datetime] = Field(default=None)
    cancelled_at: Optional[datetime] = Field(default=None)

    # Relationships
    strategy: Strategy = Relationship(back_populates="orders")
    exchange: Exchange = Relationship(back_populates="orders")
    trades: List["Trade"] = Relationship(back_populates="order")


class Trade(SQLModel, table=True):
    """Executed trades and PnL tracking."""

    __tablename__ = "trades"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    exchange_trade_id: Optional[str] = Field(max_length=100, default=None)

    # Trade details
    symbol: str = Field(max_length=20)
    side: OrderSide
    trade_type: TradeType

    # Execution details
    quantity: Decimal = Field(decimal_places=8)
    price: Decimal = Field(decimal_places=8)
    total_value: Decimal = Field(decimal_places=8)  # quantity * price

    # Fees
    commission: Decimal = Field(default=Decimal("0"), decimal_places=8)
    commission_asset: str = Field(max_length=10, default="USDT")

    # PnL calculation
    realized_pnl: Optional[Decimal] = Field(default=None, decimal_places=8)
    unrealized_pnl: Optional[Decimal] = Field(default=None, decimal_places=8)

    # Foreign keys
    order_id: int = Field(foreign_key="orders.id")
    strategy_id: int = Field(foreign_key="strategies.id")

    # Timestamps
    executed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    # Relationships
    order: Order = Relationship(back_populates="trades")
    strategy: Strategy = Relationship(back_populates="trades")


class Position(SQLModel, table=True):
    """Current positions for each strategy."""

    __tablename__ = "positions"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)

    # Position details
    symbol: str = Field(max_length=20)
    side: OrderSide  # LONG (BUY) or SHORT (SELL)

    # Quantities
    quantity: Decimal = Field(decimal_places=8)
    entry_price: Decimal = Field(decimal_places=8)
    current_price: Decimal = Field(decimal_places=8)

    # PnL
    unrealized_pnl: Decimal = Field(default=Decimal("0"), decimal_places=8)
    realized_pnl: Decimal = Field(default=Decimal("0"), decimal_places=8)

    # Risk management
    stop_loss_price: Optional[Decimal] = Field(default=None, decimal_places=8)
    take_profit_price: Optional[Decimal] = Field(default=None, decimal_places=8)

    # Status
    is_open: bool = Field(default=True)

    # Foreign keys
    strategy_id: int = Field(foreign_key="strategies.id")

    # Timestamps
    opened_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    closed_at: Optional[datetime] = Field(default=None)
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    # Relationships
    strategy: Strategy = Relationship(back_populates="positions")


class BotHealth(SQLModel, table=True):
    """Bot status and health monitoring."""

    __tablename__ = "bot_health"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)

    # Bot status
    status: BotStatus = Field(default=BotStatus.OFFLINE)

    # System metrics
    cpu_usage: Optional[Decimal] = Field(default=None, decimal_places=2)
    memory_usage: Optional[Decimal] = Field(default=None, decimal_places=2)
    disk_usage: Optional[Decimal] = Field(default=None, decimal_places=2)

    # Trading metrics
    total_orders_today: int = Field(default=0)
    successful_orders_today: int = Field(default=0)
    failed_orders_today: int = Field(default=0)

    # Error tracking
    last_error: Optional[str] = Field(max_length=1000, default=None)
    error_count_today: int = Field(default=0)

    # Network connectivity
    exchange_connection_status: Dict[str, bool] = Field(default={}, sa_column=Column(JSON))
    api_response_times: Dict[str, float] = Field(default={}, sa_column=Column(JSON))

    # Timestamps
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_heartbeat: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class Balance(SQLModel, table=True):
    """Account balances for each exchange."""

    __tablename__ = "balances"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)

    # Balance details
    asset: str = Field(max_length=10)  # e.g., "BTC", "USDT"
    free_balance: Decimal = Field(decimal_places=8)  # Available balance
    locked_balance: Decimal = Field(default=Decimal("0"), decimal_places=8)  # Locked in orders
    total_balance: Decimal = Field(decimal_places=8)  # free + locked

    # USD equivalent (for reporting)
    usd_value: Optional[Decimal] = Field(default=None, decimal_places=2)

    # Foreign keys
    exchange_id: int = Field(foreign_key="exchanges.id")

    # Timestamps
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    # Relationships
    exchange: Exchange = Relationship()


class RiskMetrics(SQLModel, table=True):
    """Risk management metrics and limits."""

    __tablename__ = "risk_metrics"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)

    # Daily metrics
    daily_pnl: Decimal = Field(default=Decimal("0"), decimal_places=8)
    daily_volume: Decimal = Field(default=Decimal("0"), decimal_places=8)
    daily_trades: int = Field(default=0)

    # Running totals
    total_pnl: Decimal = Field(default=Decimal("0"), decimal_places=8)
    total_volume: Decimal = Field(default=Decimal("0"), decimal_places=8)
    total_trades: int = Field(default=0)

    # Risk limits (per strategy)
    max_position_value: Decimal = Field(decimal_places=8)
    max_daily_loss: Decimal = Field(decimal_places=8)
    max_total_loss: Decimal = Field(decimal_places=8)

    # Current risk exposure
    current_exposure: Decimal = Field(default=Decimal("0"), decimal_places=8)
    leverage_used: Decimal = Field(default=Decimal("1"), decimal_places=2)

    # Risk flags
    stop_loss_triggered: bool = Field(default=False)
    daily_limit_reached: bool = Field(default=False)
    total_limit_reached: bool = Field(default=False)

    # Foreign keys
    strategy_id: int = Field(foreign_key="strategies.id")

    # Timestamps
    date: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    )
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    # Relationships
    strategy: Strategy = Relationship()


# Non-persistent schemas (for validation, API requests/responses)
class ExchangeCreate(SQLModel, table=False):
    name: str = Field(max_length=100)
    api_key: str = Field(max_length=255)
    api_secret: str = Field(max_length=255)
    sandbox_mode: bool = Field(default=True)
    config: Dict[str, Any] = Field(default={})


class StrategyCreate(SQLModel, table=False):
    name: str = Field(max_length=100)
    description: str = Field(max_length=500, default="")
    symbol: str = Field(max_length=20)
    base_currency: str = Field(max_length=10)
    quote_currency: str = Field(max_length=10)
    max_position_size: Decimal = Field(decimal_places=8)
    min_order_size: Decimal = Field(decimal_places=8)
    stop_loss_percentage: Decimal = Field(decimal_places=4)
    max_daily_loss: Decimal = Field(decimal_places=8)
    max_total_loss: Decimal = Field(decimal_places=8)
    strategy_config: Dict[str, Any] = Field(default={})
    exchange_id: int


class StrategyUpdate(SQLModel, table=False):
    name: Optional[str] = Field(default=None, max_length=100)
    description: Optional[str] = Field(default=None, max_length=500)
    status: Optional[StrategyStatus] = Field(default=None)
    max_position_size: Optional[Decimal] = Field(default=None, decimal_places=8)
    stop_loss_percentage: Optional[Decimal] = Field(default=None, decimal_places=4)
    max_daily_loss: Optional[Decimal] = Field(default=None, decimal_places=8)
    max_total_loss: Optional[Decimal] = Field(default=None, decimal_places=8)
    strategy_config: Optional[Dict[str, Any]] = Field(default=None)


class OrderCreate(SQLModel, table=False):
    symbol: str = Field(max_length=20)
    side: OrderSide
    order_type: OrderType
    quantity: Decimal = Field(decimal_places=8)
    price: Optional[Decimal] = Field(default=None, decimal_places=8)
    stop_price: Optional[Decimal] = Field(default=None, decimal_places=8)
    client_order_id: Optional[str] = Field(default=None, max_length=100)
    strategy_id: int


class OrderUpdate(SQLModel, table=False):
    status: Optional[OrderStatus] = Field(default=None)
    filled_quantity: Optional[Decimal] = Field(default=None, decimal_places=8)
    average_fill_price: Optional[Decimal] = Field(default=None, decimal_places=8)
    exchange_order_id: Optional[str] = Field(default=None, max_length=100)
    error_message: Optional[str] = Field(default=None, max_length=500)


class PositionResponse(SQLModel, table=False):
    """Response schema for position data."""

    id: int
    symbol: str
    side: OrderSide
    quantity: Decimal
    entry_price: Decimal
    current_price: Decimal
    unrealized_pnl: Decimal
    realized_pnl: Decimal
    is_open: bool
    opened_at: str  # ISO format
    updated_at: str  # ISO format


class BotHealthResponse(SQLModel, table=False):
    """Response schema for bot health data."""

    status: BotStatus
    cpu_usage: Optional[Decimal]
    memory_usage: Optional[Decimal]
    total_orders_today: int
    successful_orders_today: int
    failed_orders_today: int
    error_count_today: int
    last_error: Optional[str]
    timestamp: str  # ISO format
    last_heartbeat: str  # ISO format


class BalanceResponse(SQLModel, table=False):
    """Response schema for balance data."""

    asset: str
    free_balance: Decimal
    locked_balance: Decimal
    total_balance: Decimal
    usd_value: Optional[Decimal]
    updated_at: str  # ISO format


class RiskMetricsResponse(SQLModel, table=False):
    """Response schema for risk metrics."""

    daily_pnl: Decimal
    daily_volume: Decimal
    daily_trades: int
    total_pnl: Decimal
    current_exposure: Decimal
    stop_loss_triggered: bool
    daily_limit_reached: bool
    total_limit_reached: bool
    updated_at: str  # ISO format
