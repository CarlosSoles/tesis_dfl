from __future__ import annotations

from io import BytesIO
from pathlib import Path
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db, require_roles
from app.db.models import User, UserRole
from app.repositories.weekly_file_repository import get_by_id, list_files
from app.schemas.weekly_file import WeeklyFileRead, WeeklyFileUploadResponse
from app.services.weekly_file_service import (
    WeeklyFileConflictError,
    WeeklyFileTooLargeError,
    WeeklyFileValidationError,
    create_weekly_file,
)
from app.services.weekly_template_service import build_weekly_template

router = APIRouter(prefix="/weekly-files")


@router.get("/template")
def download_template(current_user: User = Depends(get_current_user)) -> StreamingResponse:
    content = build_weekly_template()
    return StreamingResponse(
        BytesIO(content),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="plantilla_carga_semanal.xlsx"'},
    )


@router.post("", response_model=WeeklyFileUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_weekly_file(
    week_iso: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.BUYER, UserRole.ADMIN)),
) -> WeeklyFileUploadResponse:
    content = await file.read()
    try:
        result = create_weekly_file(
            db,
            content=content,
            filename=file.filename or "archivo.xlsx",
            week_iso=week_iso,
            user=current_user,
        )
    except WeeklyFileValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=exc.errors,
        ) from None
    except WeeklyFileConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from None
    except WeeklyFileTooLargeError as exc:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=str(exc),
        ) from None
    return WeeklyFileUploadResponse(
        weekly_file=WeeklyFileRead.model_validate(result.weekly_file),
        line_count=result.line_count,
        order_count=result.order_count,
        cash_days=result.cash_days,
    )


@router.get("", response_model=list[WeeklyFileRead])
def list_weekly_files(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[WeeklyFileRead]:
    files = list_files(db, limit=limit, offset=offset)
    return [WeeklyFileRead.model_validate(item) for item in files]


@router.get("/{file_id}", response_model=WeeklyFileRead)
def get_weekly_file(
    file_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> WeeklyFileRead:
    weekly_file = get_by_id(db, file_id)
    if weekly_file is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Archivo no encontrado")
    return WeeklyFileRead.model_validate(weekly_file)


@router.get("/{file_id}/download")
def download_weekly_file(
    file_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> FileResponse:
    weekly_file = get_by_id(db, file_id)
    if weekly_file is None or not weekly_file.storage_path:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Archivo no encontrado",
        )
    path = Path(weekly_file.storage_path)
    if not path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="El archivo ya no está disponible en el servidor.",
        )
    return FileResponse(
        path,
        filename=weekly_file.original_filename,
        media_type=(
            "text/csv"
            if path.suffix.lower() == ".csv"
            else "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        ),
    )
