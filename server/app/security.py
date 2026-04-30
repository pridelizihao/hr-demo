import hashlib
import hmac
import secrets
from datetime import datetime, timedelta

from jose import jwt, JWTError

SECRET_KEY = "change-me-to-a-random-string"
ALGORITHM = "HS256"
EXPIRE_MINUTES = 60 * 24
PBKDF2_ALGORITHM = "sha256"
PBKDF2_ITERATIONS = 310_000
SALT_BYTES = 16

# 请在生产环境中改为安全随机的密钥（不要把密钥写入源码仓库）


def _pbkdf2_digest(password: str, salt_hex: str, iterations: int) -> str:
    digest = hashlib.pbkdf2_hmac(
        PBKDF2_ALGORITHM,
        password.encode("utf-8"),
        bytes.fromhex(salt_hex),
        iterations,
    )
    return digest.hex()

def hash_password(p: str) -> str:
    """
    对明文密码进行哈希并返回哈希值。

    参数:
    - p: 明文密码（字符串）

    返回:
    - 哈希后的密码字符串（可存储到数据库）

    说明:
    - 使用标准库 `hashlib.pbkdf2_hmac()` 生成 PBKDF2-SHA256 哈希。
    - 存储格式为 `pbkdf2_sha256$iterations$salt_hex$digest_hex`。
    """
    salt_hex = secrets.token_hex(SALT_BYTES)
    digest_hex = _pbkdf2_digest(p, salt_hex, PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt_hex}${digest_hex}"

def verify_password(p: str, h: str) -> bool:
    """
    验证明文密码是否与存储的哈希匹配。

    参数:
    - p: 明文密码（字符串）
    - h: 存储的哈希字符串（来自数据库）

    返回:
    - 布尔值：匹配返回 True，反之 False

    说明:
    - 仅校验当前项目生成的 `pbkdf2_sha256` 格式密码哈希。
    - 对格式错误或旧哈希直接返回 False。
    """
    try:
        scheme, iterations_text, salt_hex, digest_hex = h.split("$", 3)
        if scheme != "pbkdf2_sha256":
            return False
        expected = _pbkdf2_digest(p, salt_hex, int(iterations_text))
        return hmac.compare_digest(expected, digest_hex)
    except (ValueError, TypeError):
        return False

def create_token(user_id: int, role: str) -> str:
    """
    为指定用户创建一个 JWT 访问令牌。

    参数:
    - user_id: 用户 ID（整数），将以字符串形式放入 token 的 `sub` 字段
    - role: 用户角色（字符串），存入 token 的 `role` 字段

    返回:
    - 编码后的 JWT 字符串

    载荷示例:
    {
        "sub": "123",
        "role": "admin",
        "exp": <过期时间 UTC datetime>
    }

    说明:
    - 使用 `jose.jwt.encode`，算法为 HS256（对称签名）。
    - 请确保 `SECRET_KEY` 保密；如需更强保护，考虑使用非对称签名（RS256）。
    """
    payload = {
        "sub": str(user_id),
        "role": role,
        "exp": datetime.utcnow() + timedelta(minutes=EXPIRE_MINUTES),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

def decode_token(token: str) -> dict:
    """
    解码并验证 JWT，返回解码后的载荷或空字典。

    参数:
    - token: 待解码的 JWT 字符串

    返回:
    - 解码后的载荷字典（验证通过）
    - 若解码或验证失败，返回空字典（{}）

    说明:
    - 当前实现对所有解码错误一律返回空字典；调用方应该根据返回值判断并返回适当的 401/403 响应。
    - 为了更丰富的错误处理，可能需要捕获不同异常并返回更明确的错误信息。
    """
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        return {}
