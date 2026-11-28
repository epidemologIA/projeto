from datetime import UTC, datetime

from .extensions import db


def _agora() -> datetime:
    return datetime.now(UTC)


class TimestampMixin:
    criado_em = db.Column(db.DateTime(timezone=True), default=_agora, nullable=False)
    atualizado_em = db.Column(
        db.DateTime(timezone=True), default=_agora, onupdate=_agora, nullable=False
    )


class Usuario(TimestampMixin, db.Model):
    """Pessoa cadastrada (site ou WhatsApp) para receber alertas da sua região."""

    __tablename__ = "usuarios"

    numero = db.Column(db.String(13), primary_key=True)  # WhatsApp, só dígitos: 55 + DDD + número
    nome = db.Column(db.String(120), nullable=False)
    cidade = db.Column(db.String(120), nullable=False, index=True)
    estado = db.Column(db.String(2), nullable=False, index=True)
    macro_regiao = db.Column(db.String(120))


class Farmacia(TimestampMixin, db.Model):
    """Farmácia cadastrada para receber relatórios de demanda."""

    __tablename__ = "farmacias"

    cnpj = db.Column(db.String(14), primary_key=True)  # só dígitos
    nome = db.Column(db.String(200), nullable=False)
    email = db.Column(db.String(254), nullable=False, unique=True)
    cidade = db.Column(db.String(120), nullable=False, index=True)
    estado = db.Column(db.String(2), nullable=False, index=True)
    macro_regiao = db.Column(db.String(120))


doenca_medicamento = db.Table(
    "doenca_medicamento",
    db.Column(
        "doenca_id", db.Integer, db.ForeignKey("doencas.id", ondelete="CASCADE"), primary_key=True
    ),
    db.Column(
        "medicamento_id",
        db.Integer,
        db.ForeignKey("medicamentos.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


class Medicamento(db.Model):
    __tablename__ = "medicamentos"

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(200), nullable=False, unique=True)

    doencas = db.relationship(
        "Doenca",
        secondary=doenca_medicamento,
        back_populates="medicamentos",
        order_by="Doenca.nome",
    )


class Doenca(db.Model):
    __tablename__ = "doencas"

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(120), nullable=False, unique=True)

    medicamentos = db.relationship(
        "Medicamento",
        secondary=doenca_medicamento,
        back_populates="doencas",
        order_by="Medicamento.nome",
    )
