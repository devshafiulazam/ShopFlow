from datetime import datetime
from sqlalchemy import Column, Integer, String, Numeric, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base


class Payment(Base):
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id", ondelete="CASCADE"), unique=True, nullable=False)
    amount = Column(Numeric(12, 2), nullable=False)
    payment_method = Column(String(40), nullable=False)  # Cash, bKash, Nagad, Card
    payment_status = Column(String(30), nullable=False, default="PAID")  # PAID, PARTIAL, PENDING
    payment_date = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Order -> Payment
    order = relationship("Order", back_populates="payment")

    def __repr__(self):
        return f"<Payment(id={self.id}, order_id={self.order_id}, amount={self.amount}, status='{self.payment_status}')>"