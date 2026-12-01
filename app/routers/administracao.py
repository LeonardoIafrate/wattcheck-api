from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app import models, schemas
from app.auth import admin_atual
from app.database import get_db
from app.routers.comum import garante_outro_admin, passar_residencias_adiante, salvar
from app.seguranca import hash_senha

router = APIRouter(prefix="/admin", tags=["Administração"])


def _conta(db: Session, usuario_id: int) -> models.Usuario:
    conta = db.get(models.Usuario, usuario_id)
    if conta is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conta não encontrada")
    return conta


@router.post(
    "/admins",
    response_model=schemas.ContaResumo,
    status_code=status.HTTP_201_CREATED,
    summary="Cria uma conta de administrador",
)
def criar_admin(
    dados: schemas.UsuarioCriar, _: models.Usuario = Depends(admin_atual), db: Session = Depends(get_db)
):
    conta = models.Usuario(
        cpf=dados.cpf,
        email=dados.email,
        nome=dados.nome,
        data_nascimento=dados.data_nascimento,
        senha_hash=hash_senha(dados.senha),
        papel=models.PAPEL_ADMIN,
    )
    db.add(conta)
    salvar(db, "Já existe uma conta com este CPF ou e-mail")
    return conta


@router.get("/contas", response_model=schemas.ContasPagina, summary="Lista as contas, com busca e páginas")
def listar_contas(
    busca: str | None = Query(None, max_length=120, description="Parte do nome ou do e-mail"),
    limit: int = Query(20, ge=1, le=100, description="Contas por página"),
    offset: int = Query(0, ge=0, description="Quantas contas pular (página 2 com limit=20: offset=20)"),
    _: models.Usuario = Depends(admin_atual),
    db: Session = Depends(get_db),
):
    """Mostra só nome, e-mail, papel e se a conta está ativa. O admin não vê
    CPF, data de nascimento nem as residências e aparelhos de ninguém."""
    filtro = select(models.Usuario)
    if busca and busca.strip():
        termo = f"%{busca.strip().lower()}%"
        filtro = filtro.where(
            or_(func.lower(models.Usuario.nome).like(termo), func.lower(models.Usuario.email).like(termo))
        )
    total = db.scalar(select(func.count()).select_from(filtro.subquery()))
    contas = db.scalars(filtro.order_by(models.Usuario.id).limit(limit).offset(offset)).all()
    return schemas.ContasPagina(total=total, limit=limit, offset=offset, contas=contas)


@router.patch(
    "/contas/{usuario_id}", response_model=schemas.ContaResumo, summary="Bloqueia ou desbloqueia uma conta"
)
def alterar_status(
    usuario_id: int,
    dados: schemas.ContaStatus,
    _: models.Usuario = Depends(admin_atual),
    db: Session = Depends(get_db),
):
    conta = _conta(db, usuario_id)
    if not dados.ativo:
        garante_outro_admin(db, conta)
    conta.ativo = dados.ativo
    if dados.ativo:  # desbloquear também libera o login travado por senhas erradas
        tentativa = db.get(models.TentativaLogin, conta.email)
        if tentativa:
            db.delete(tentativa)
    db.commit()
    return conta


@router.delete("/contas/{usuario_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Exclui uma conta")
def excluir_conta(usuario_id: int, _: models.Usuario = Depends(admin_atual), db: Session = Depends(get_db)):
    conta = _conta(db, usuario_id)
    garante_outro_admin(db, conta)
    passar_residencias_adiante(db, conta)
    db.delete(conta)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
