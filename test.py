import json
from urllib.parse import quote

import uvicorn
from qcloud_cos import CosS3Client, CosConfig
from tencentcloud.common.credential import Credential

from utils.const import MINUTE_SEC, HOUR_SEC
from utils.helpers.credential_helper import TencentCredentialHelper


def test_cos_credential():
    credential_helper = TencentCredentialHelper()
    policy_dict = {
        "version": "2.0",
        "statement": [
            {
                "effect": "allow",
                "action": [
                    "name/cos:PutObject",
                    "name/cos:InitiateMultipartUpload",
                    "name/cos:CompleteMultipartUpload",
                    "name/cos:AbortMultipartUpload",
                    "name/cos:UploadPart",
                    "name/cos:ListParts",
                    "name/cos:ListMultipartUploads"
                ],
                "resource": [
                    "qcs::cos:ap-beijing:uid/1330865413:prefix//1330865413/private/1/test.mp4"
                ]
            }
        ]
    }
    policy_str = json.dumps(policy_dict)
    policy_str = quote(policy_str)
    print("policy_str:", policy_str)
    cred = credential_helper.get_cred(
        params={
            "Name": "test-user",
            "Policy": policy_str,
            "DurationSeconds": 10 * MINUTE_SEC,
        }
    )
    print(cred)

    file_path = r"D:\Documents\obsStudio\字节-2面-2025-10-29.mp4"
    tconf = CosConfig(Region="ap-beijing", SecretId=cred.secret_id, SecretKey=cred.secret_key, Token=cred.token,
                      Scheme="https")
    tclient = CosS3Client(tconf)

    def cb(progress: int, total: int):
        print(f"progress: {progress}, total: {total}, progress: {progress / total * 100:.2f}%")

    tclient.upload_file(
        Bucket="private-1330865413",
        Key="1/test.mp4",
        LocalFilePath=file_path,
        progress_callback=cb,
    )





# Test FastAPI backend
from fastapi import FastAPI, Request, Body

app = FastAPI()

@app.post("/api/callback/cos-status")
def cos_status(req: Request, body = Body(...)):
    headers = req.headers
    print(headers)
    print(body)
    return {"message": "cos status callback successful"}


def test():
    uvicorn.run(
        app, host="0.0.0.0", port=8000,
        ssl_certfile="resources/certificates/AIpack_backend.crt",
        ssl_keyfile="resources/certificates/AIpack_backend.key",
    )

if __name__ == "__main__":
    test()
