import json
from pathlib import Path

from fastapi import APIRouter

from app.core.config import settings
from app.schemas.perfil import PerfilUsuario

router = APIRouter(prefix="/perfil", tags=["Perfil do estudante"])


def _arquivo() -> Path:
    return Path(settings.PERFIL_PATH)


@router.get("", response_model=PerfilUsuario)
def get_perfil():
    p = _arquivo()
    if not p.exists():
        return PerfilUsuario()
    try:
        return PerfilUsuario.model_validate(json.loads(p.read_text(encoding="utf-8")))
    except ValueError:
        return PerfilUsuario()


@router.put("", response_model=PerfilUsuario)
def put_perfil(perfil: PerfilUsuario):
    p = _arquivo()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(perfil.model_dump_json(indent=2), encoding="utf-8")
    return perfil
