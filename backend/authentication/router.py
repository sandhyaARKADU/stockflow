# ==========================================
# 1. IMPORT FASTAPI COMPONENTS
# ==========================================

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Response,
    status
)


# ==========================================
# 2. IMPORT SQLALCHEMY SESSION
# ==========================================

from sqlalchemy.orm import Session


# ==========================================
# 3. IMPORT CORE COMPONENTS
# ==========================================

from core.database import get_db
from core.config import settings


# ==========================================
# 4. IMPORT USER MODEL
# ==========================================

from models.user import User


# ==========================================
# 5. IMPORT AUTHENTICATION SCHEMAS
# ==========================================

from authentication.schemas import (
    RegisterRequest,
    LoginRequest,
    UserResponse,
    TokenResponse,
    ChangePasswordRequest
)


# ==========================================
# 6. IMPORT AUTHENTICATION SERVICES
# ==========================================

from authentication.service import (
    register_user,
    authenticate_user,
    change_password,
    build_user_response,
    DuplicateEmailError,
    DefaultRoleNotFoundError,
    InvalidCredentialsError,
    InactiveAccountError,
    InvalidCurrentPasswordError
)


# ==========================================
# 7. IMPORT SECURITY FUNCTIONS
# ==========================================

from authentication.security import (
    create_access_token
)


# ==========================================
# 8. IMPORT AUTHENTICATION DEPENDENCIES
# ==========================================

from authentication.dependencies import (
    get_current_user
)


# ==========================================
# 9. INITIALIZE AUTHENTICATION ROUTER
# ==========================================

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


# ==========================================
# 10. REGISTER NEW USER
# ==========================================

@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED
)
def register(
    user_data: RegisterRequest,
    db: Session = Depends(get_db)
):

    try:

        # Register user using service layer
        user = register_user(
            db=db,
            user_data=user_data
        )

        # Return safe user response
        return build_user_response(user)

    except DuplicateEmailError:

        # Reject duplicate email registration
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered"
        ) from None

    except DefaultRoleNotFoundError:

        # Handle unavailable registration role
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Registration is temporarily unavailable"
        ) from None


# ==========================================
# 11. LOGIN USER
# ==========================================

@router.post(
    "/login",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK
)
def login(
    login_data: LoginRequest,
    response: Response,
    db: Session = Depends(get_db)
):

    try:

        # Verify email, password and account status
        user = authenticate_user(
            db=db,
            login_data=login_data
        )

        # Generate JWT access token bound to current token_version
        access_token = create_access_token(
            user_id=user.id,
            token_version=getattr(user, "token_version", 1) or 1
        )

        # Prevent caching of token response
        response.headers["Cache-Control"] = "no-store"
        response.headers["Pragma"] = "no-cache"

        # Return JWT token response
        return TokenResponse(
            access_token=access_token,
            token_type="bearer",
            expires_in=(
                settings.access_token_expire_minutes * 60
            )
        )

    except InvalidCredentialsError:

        # Reject invalid email or password
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={
                "WWW-Authenticate": "Bearer"
            }
        ) from None

    except InactiveAccountError:

        # Reject inactive user account
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is inactive. Contact administrator."
        ) from None


# ==========================================
# 12. GET CURRENT USER PROFILE
# ==========================================

@router.get(
    "/me",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK
)
def get_profile(
    current_user: User = Depends(get_current_user)
):

    # Return authenticated user's safe profile
    return build_user_response(current_user)


# ==========================================
# 13. CHANGE USER PASSWORD
# ==========================================

@router.patch(
    "/change-password",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response
)
def update_password(
    password_data: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    try:

        # Verify and update current user's password
        change_password(
            db=db,
            user_id=current_user.id,
            password_data=password_data
        )

        # Return successful response without body
        return Response(
            status_code=status.HTTP_204_NO_CONTENT
        )

    except InvalidCurrentPasswordError:

        # Reject incorrect current password
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect"
        ) from None

    except InactiveAccountError:

        # Reject unavailable or inactive account
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is unavailable"
        ) from None