from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app import models, schemas
from app.auth import usuario_atual
from app.database import get_db
from app.routers.comum import aplicar_alteracoes, garante_outro_admin, passar_residencias_adiante, salvar
from app.seguranca import hash_senha, verificar_senha

router = APIRouter(prefix="/usuarios/me", tags=["Minha conta"])


@router.get("", response_model=schemas.UsuarioSaida, summary="Mostra os meus dados")
def meus_dados(usuario: models.Usuario = Depends(usuario_atual)):
    return usuario


@router.patch("", response_model=schemas.UsuarioSaida, summary="Altera os meus dados")
def alterar_meus_dados(
    dados: schemas.UsuarioAlterar,
    usuario: models.Usuario = Depends(usuario_atual),
    db: Session = Depends(get_db),
):
    aplicar_alteracoes(usuario, dados.model_dump(exclude_unset=True))
    salvar(db, "Já existe uma conta com este e-mail")
    return usuario


@router.put("/senha", status_code=status.HTTP_204_NO_CONTENT, summary="Troca a minha senha")
def trocar_senha(
    dados: schemas.TrocarSenha,
    usuario: models.Usuario = Depends(usuario_atual),
    db: Session = Depends(get_db),
):
    if not verificar_senha(dados.senha_atual, usuario.senha_hash):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Senha atual incorreta")
    usuario.senha_hash = hash_senha(dados.nova_senha)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("", status_code=status.HTTP_204_NO_CONTENT, summary="Exclui a minha conta")
def excluir_minha_conta(usuario: models.Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    """Exclui a conta e a participação da pessoa nas famílias. Cada casa de que ela é dona
    passa para o membro que está na família há mais tempo; casa sem outros membros é excluída."""
    garante_outro_admin(db, usuario)
    passar_residencias_adiante(db, usuario)
    db.delete(usuario)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
