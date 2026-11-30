import os
import io
import zipfile
from Crypto.Util.number import getPrime, isPrime, bytes_to_long

def generate_challenge():
    # 1. Read dynamic flag
    raw_flag = os.environ.get("FLAG", "flag{fermat_factorization_is_easy_1a2b3c}").strip()
    flag = raw_flag.encode('utf-8')
    m = bytes_to_long(flag)
    
    # Both primes must allow the public exponent to be inverted.
    e = 65537
    bits = max(512, (m.bit_length() + 3) // 2)
    p = getPrime(bits)
    while (p - 1) % e == 0:
        p = getPrime(bits)
    
    # 3. Generate a close prime q (sequential search starting right after p)
    q = p + 2
    while (q - 1) % e == 0 or not isPrime(q):
        q += 2
        
    # 4. Compute RSA parameters
    n = p * q
    c = pow(m, e, n)
    
    # 5. Format parameters
    params_content = (
        "# RSA Challenge Parameters\n"
        "# Factor N to find p and q, then decrypt c.\n\n"
        f"n = {n}\n"
        f"e = {e}\n"
        f"c = {c}\n"
    )
    
    # 6. Create ZIP archive in memory
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
        zip_file.writestr("params.txt", params_content)
        
    zip_buffer.seek(0)
    return zip_buffer.getvalue()
