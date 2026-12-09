"""Startup recovery of conversions interrupted by a crash, power loss or a killed process.

A normal close cancels the queue (MainWindow.shutdown). Anything else leaves history rows as
"queued"/"processing" forever, since the queue lives only in memory: they are closed here.
"""

import sqlite3
from datetime import datetime
from pathlib import Path

from app.utils.constants import ConversionState

INTERRUPTED_MESSAGE = "Interrompida: o aplicativo foi encerrado durante a conversão"

_UNFINISHED = (
    ConversionState.PENDING.value,
    ConversionState.QUEUED.value,
    ConversionState.PROCESSING.value,
    ConversionState.PAUSED.value,
)


def recover_interrupted_conversions(connection: sqlite3.Connection, logger=None) -> int:
    """Mark unfinished conversions as failed and delete the partial output of the started ones.

    Deleting is safe: a conversion never starts over a file that already exists
    (FFmpegService.convert), so the file at output_path was written by that conversion.
    Returns how many conversions were recovered.
    """
    placeholders = ",".join("?" * len(_UNFINISHED))
    rows = connection.execute(
        f"SELECT id, state, output_path FROM conversions WHERE state IN ({placeholders})",
        _UNFINISHED,
    ).fetchall()

    for row_id, state, output_path in rows:
        if state in (ConversionState.PROCESSING.value, ConversionState.PAUSED.value) and output_path:
            partial = Path(output_path)
            try:
                if partial.is_file():
                    partial.unlink()
                    if logger:
                        logger.info(f"Arquivo parcial de conversão interrompida removido: {partial}")
            except OSError as e:
                if logger:
                    logger.warning(f"Não foi possível remover o arquivo parcial {partial}: {e}")

    now = datetime.now().isoformat(sep=" ")
    connection.executemany(
        "UPDATE conversions SET state = ?, error_message = ?, end_time = ?, updated_at = ? "
        "WHERE id = ?",
        [(ConversionState.FAILED.value, INTERRUPTED_MESSAGE, now, now, row[0]) for row in rows],
    )
    connection.commit()
    if rows and logger:
        logger.warning(f"{len(rows)} conversão(ões) interrompida(s) marcada(s) como falha")
    return len(rows)
