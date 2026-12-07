import hashlib
import hmac
import secrets

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import Bike, GPSDevice, User
from app.schemas import (
    GPSDeviceCreateRequest,
    GPSDeviceLocationUpdateRequest,
    GPSDeviceRegistrationResponse,
    GPSDeviceResponse,
)

router = APIRouter(prefix="/api/v1/gps", tags=["gps"])
_device_bearer_scheme = HTTPBearer(auto_error=False)


@router.get("", response_model=list[GPSDeviceResponse])
def list_gps_devices(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> list[GPSDeviceResponse]:
    devices = db.scalars(select(GPSDevice).order_by(GPSDevice.gps_code)).all()
    bikes_by_gps = {
        bike.gps_code: bike.bike_number
        for bike in db.scalars(select(Bike).where(Bike.gps_code.is_not(None))).all()
    }
    return [
        GPSDeviceResponse(
            id=device.id,
            gps_code=device.gps_code,
            latitude=device.latitude,
            longitude=device.longitude,
            is_active=device.is_active,
            connected_bike_number=bikes_by_gps.get(device.gps_code),
        )
        for device in devices
    ]


@router.post(
    "",
    response_model=GPSDeviceRegistrationResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_gps_device(
    payload: GPSDeviceCreateRequest,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> GPSDeviceRegistrationResponse:
    device_token = secrets.token_urlsafe(32)
    device = GPSDevice(
        gps_code=payload.gps_code,
        latitude=None,
        longitude=None,
        is_active=True,
        api_token_hash=_hash_device_token(device_token),
    )
    db.add(device)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        if db.scalar(
            select(GPSDevice.id).where(GPSDevice.gps_code == payload.gps_code)
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Kode GPS sudah terdaftar",
            ) from None
        raise

    db.refresh(device)
    return _registration_response(db, device, device_token)


@router.post(
    "/location",
    status_code=status.HTTP_204_NO_CONTENT,
)
def update_gps_location(
    payload: GPSDeviceLocationUpdateRequest,
    credentials: HTTPAuthorizationCredentials | None = Depends(_device_bearer_scheme),
    db: Session = Depends(get_db),
) -> None:
    if credentials is None:
        raise _invalid_device_token()

    device = db.scalar(
        select(GPSDevice).where(
            GPSDevice.gps_code == payload.gps_code,
            GPSDevice.is_active.is_(True),
        )
    )
    if (
        device is None
        or device.api_token_hash is None
        or not hmac.compare_digest(
            _hash_device_token(credentials.credentials),
            device.api_token_hash,
        )
    ):
        raise _invalid_device_token()

    device.latitude = payload.latitude
    device.longitude = payload.longitude
    db.commit()


@router.post(
    "/{gps_id}/token",
    response_model=GPSDeviceRegistrationResponse,
)
def rotate_gps_device_token(
    gps_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> GPSDeviceRegistrationResponse:
    device = db.get(GPSDevice, gps_id)
    if device is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Perangkat GPS tidak ditemukan",
        )

    device_token = secrets.token_urlsafe(32)
    device.api_token_hash = _hash_device_token(device_token)
    db.commit()
    db.refresh(device)
    return _registration_response(db, device, device_token)


@router.delete("/{gps_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_gps_device(
    gps_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> None:
    device = db.get(GPSDevice, gps_id)
    if device is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Perangkat GPS tidak ditemukan",
        )
    if db.scalar(select(Bike.id).where(Bike.gps_code == device.gps_code)):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Lepaskan GPS dari sepeda sebelum menghapus kode GPS",
        )
    db.delete(device)
    db.commit()


def _hash_device_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _invalid_device_token() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token perangkat tidak valid atau perangkat nonaktif",
        headers={"WWW-Authenticate": "Bearer"},
    )


def _registration_response(
    db: Session,
    device: GPSDevice,
    device_token: str,
) -> GPSDeviceRegistrationResponse:
    bike_number = db.scalar(
        select(Bike.bike_number).where(Bike.gps_code == device.gps_code)
    )
    return GPSDeviceRegistrationResponse(
        id=device.id,
        gps_code=device.gps_code,
        latitude=device.latitude,
        longitude=device.longitude,
        is_active=device.is_active,
        connected_bike_number=bike_number,
        device_token=device_token,
    )
