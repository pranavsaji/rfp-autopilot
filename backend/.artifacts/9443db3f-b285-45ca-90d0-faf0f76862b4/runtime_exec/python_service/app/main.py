from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr, Field
from typing import List, Optional
from enum import Enum
import uvicorn

# OAuth2 scheme placeholder
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

app = FastAPI(
    title="Enterprise Procurement Management System Backend",
    description="Backend API for procurement workflows, vendor, contract, compliance, and security management.",
    version="1.0.0"
)

# CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Enums ---
class Role(str, Enum):
    procurement_officer = "Procurement Officer"
    contract_manager = "Contract Manager"
    compliance_auditor = "Compliance Auditor"
    vendor = "Vendor"

class PurchaseRequestStatus(str, Enum):
    draft = "Draft"
    submitted = "Submitted"
    approved = "Approved"
    rejected = "Rejected"

# --- Models ---
class User(BaseModel):
    id: int
    username: str
    email: EmailStr
    role: Role

class Vendor(BaseModel):
    vendor_id: int
    name: str
    contact_info: str
    qualifications: Optional[str]
    performance_metrics: Optional[str]

class PurchaseRequestItem(BaseModel):
    description: str
    quantity: int = Field(..., gt=0)
    unit_price: float = Field(..., gt=0)

class PurchaseRequest(BaseModel):
    request_id: int
    requester_id: int
    vendor_id: int
    items: List[PurchaseRequestItem]
    amount: float
    status: PurchaseRequestStatus

class PurchaseRequestCreate(BaseModel):
    vendor_id: int
    items: List[PurchaseRequestItem]

# --- In-memory stores (mock DB) ---
users_db = {
    "token_proc_officer": User(id=1, username="proc_officer", email="proc@example.com", role=Role.procurement_officer),
    "token_contract_mgr": User(id=2, username="contract_mgr", email="contract@example.com", role=Role.contract_manager),
    "token_compliance": User(id=3, username="compliance", email="compliance@example.com", role=Role.compliance_auditor),
    "token_vendor": User(id=4, username="vendor_user", email="vendor@example.com", role=Role.vendor),
}

purchase_requests_db = {}
purchase_request_counter = 1

# --- Dependency ---
async def get_current_user(token: str = Depends(oauth2_scheme)) -> User:
    user = users_db.get(token)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication credentials")
    return user

# --- Role-based access control ---
def require_roles(*allowed_roles: Role):
    async def role_checker(user: User = Depends(get_current_user)):
        if user.role not in allowed_roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Operation not permitted")
        return user
    return role_checker

# --- Routes ---
@app.get("/health", tags=["Health"])
async def health_check():
    return {"status": "ok"}

@app.post("/purchase-requests", response_model=PurchaseRequest, status_code=201, tags=["Procurement"])
async def create_purchase_request(
    pr: PurchaseRequestCreate,
    user: User = Depends(require_roles(Role.procurement_officer))
):
    global purchase_request_counter
    total_amount = sum(item.quantity * item.unit_price for item in pr.items)
    new_pr = PurchaseRequest(
        request_id=purchase_request_counter,
        requester_id=user.id,
        vendor_id=pr.vendor_id,
        items=pr.items,
        amount=total_amount,
        status=PurchaseRequestStatus.submitted
    )
    purchase_requests_db[purchase_request_counter] = new_pr
    purchase_request_counter += 1
    # Trigger approval workflow (mocked)
    # In real system, would enqueue or notify approver
    return new_pr

@app.get("/purchase-requests/{request_id}", response_model=PurchaseRequest, tags=["Procurement"])
async def get_purchase_request(
    request_id: int,
    user: User = Depends(get_current_user)
):
    pr = purchase_requests_db.get(request_id)
    if not pr:
        raise HTTPException(status_code=404, detail="Purchase request not found")
    # RBAC: Procurement officers can see their own requests; compliance auditors can see all; vendors cannot
    if user.role == Role.procurement_officer and pr.requester_id != user.id:
        raise HTTPException(status_code=403, detail="Not authorized to view this purchase request")
    if user.role == Role.vendor:
        raise HTTPException(status_code=403, detail="Vendors cannot view purchase requests")
    return pr

@app.get("/users/me", response_model=User, tags=["User"])
async def read_current_user(user: User = Depends(get_current_user)):
    return user

# --- Smoke test endpoint ---
@app.get("/smoke", tags=["Test"])
async def smoke_test():
    return {"message": "Smoke test passed"}

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
