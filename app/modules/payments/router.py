from fastapi import APIRouter, Request, status

router = APIRouter(prefix="/payments", tags=["payments"])


@router.post("/webhook", status_code=status.HTTP_204_NO_CONTENT)
async def webhook(request: Request):
    # Mock provider doesn't actually call back. Endpoint exists for shape.
    _ = await request.body()
    return
