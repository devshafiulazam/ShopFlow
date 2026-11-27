from sqlalchemy import Column, Integer, String, Numeric, ForeignKey
from sqlalchemy.orm import relationship, remote
from app.database import Base


class Employee(Base):
    __tablename__ = "employees"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    role = Column(String(80), nullable=False)
    salary = Column(Numeric(12, 2), nullable=False)
    manager_id = Column(Integer, ForeignKey("employees.id", ondelete="SET NULL"), nullable=True)

    # Self Join: Employee -> Manager এবং Manager -> Subordinates
    manager = relationship(
        "Employee",
        remote_side=[id],
        back_populates="subordinates"
    )
    subordinates = relationship(
        "Employee",
        back_populates="manager"
    )

    # Employee -> Orders (One-to-Many)
    orders = relationship("Order", back_populates="employee")

    def __repr__(self):
        return f"<Employee(id={self.id}, name='{self.name}', role='{self.role}')>"