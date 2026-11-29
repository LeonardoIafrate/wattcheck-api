from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.routers.comum import aplicar_alteracoes, cpf_da_rota, salvar
from app.seguranca import hash_senha

router = APIRouter(prefix="/admins", tags=["Administradores"])


def _buscar(db: Session, cpf: str) -> models.Admin:
    admin = db.get(models.Admin, cpf)
    if admin is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Administrador não encontrado")
    return admin


@router.post(
    "",
    response_model=schemas.AdminSaida,
    status_code=status.HTTP_201_CREATED,
    summary="Cadastra um administrador",
)
def cadastrar_admin(dados: schemas.AdminCriar, db: Session = Depends(get_db)):
    admin = models.Admin(
        cpf=dados.cpf, email=dados.email, nome=dados.nome, senha_hash=hash_senha(dados.senha)
    )
    db.add(admin)
    salvar(db, "Já existe um administrador com este CPF ou e-mail")
    return admin


@router.get("/{cpf}", response_model=schemas.AdminSaida, summary="Busca um administrador")
def buscar_admin(cpf: str = Depends(cpf_da_rota), db: Session = Depends(get_db)):
    return _buscar(db, cpf)


@router.patch("/{cpf}", response_model=schemas.AdminSaida, summary="Altera um administrador")
def alterar_admin(
    dados: schemas.AdminAlterar, cpf: str = Depends(cpf_da_rota), db: Session = Depends(get_db)
):
    admin = _buscar(db, cpf)
    alteracoes = dados.model_dump(exclude_unset=True)
    if "senha" in alteracoes:
        senha = alteracoes.pop("senha")
        if senha is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="A senha não pode ser nula"
            )
        admin.senha_hash = hash_senha(senha)
    aplicar_alteracoes(admin, alteracoes)
    salvar(db, "Já existe um administrador com este e-mail")
    return admin


@router.delete("/{cpf}", status_code=status.HTTP_204_NO_CONTENT, summary="Exclui um administrador")
def excluir_admin(cpf: str = Depends(cpf_da_rota), db: Session = Depends(get_db)):
    db.delete(_buscar(db, cpf))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
