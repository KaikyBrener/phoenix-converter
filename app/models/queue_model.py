"""Queue management data models"""

from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Optional, Dict, Any
import json

from app.utils.constants import ConversionState


@dataclass(order=True)
class QueueItem:
    """Data class for queue item"""

    # PRIORIDADE PRIMEIRO PARA O PriorityQueue FUNCIONAR
    priority: int = field(default=0)

    # CAMPOS SEM COMPARAÇÃO
    task_id: str = field(compare=False, default="")
    input_path: str = field(compare=False, default="")
    output_path: str = field(compare=False, default="")
    output_format: str = field(compare=False, default="")
    state: str = field(
        compare=False,
        default=ConversionState.QUEUED.value
    )

    progress: float = field(compare=False, default=0.0)  # 0-100, from the FFmpeg output

    retry_count: int = field(compare=False, default=0)
    max_retries: int = field(compare=False, default=3)
    error_message: Optional[str] = field(compare=False, default=None)

    created_at: Optional[datetime] = field(
        compare=False,
        default_factory=datetime.now
    )

    updated_at: Optional[datetime] = field(
        compare=False,
        default_factory=datetime.now
    )

    started_at: Optional[datetime] = field(
        compare=False,
        default=None
    )

    completed_at: Optional[datetime] = field(
        compare=False,
        default=None
    )

    id: Optional[int] = field(compare=False, default=None)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""

        data = asdict(self)

        data['created_at'] = (
            self.created_at.isoformat()
            if self.created_at else None
        )

        data['updated_at'] = (
            self.updated_at.isoformat()
            if self.updated_at else None
        )

        data['started_at'] = (
            self.started_at.isoformat()
            if self.started_at else None
        )

        data['completed_at'] = (
            self.completed_at.isoformat()
            if self.completed_at else None
        )

        return data

    def to_json(self) -> str:
        """Convert to JSON string"""

        return json.dumps(self.to_dict())