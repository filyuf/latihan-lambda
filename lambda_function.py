import json
import os
import uuid
from datetime import datetime, timezone
from decimal import Decimal

import boto3

# Mengambil nama tabel dari environment variable Lambda
dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(os.environ["TABLE_NAME"])


def response(status_code, body):
    """Membuat response dengan format API Gateway proxy."""
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*"
        },
        "body": json.dumps(body, default=decimal_to_number)
    }


def decimal_to_number(value):
    """Mengubah Decimal dari DynamoDB agar dapat menjadi JSON."""
    if isinstance(value, Decimal):
        if value % 1 == 0:
            return int(value)
        return float(value)
    raise TypeError


def get_body(event):
    """Membaca JSON dari request body."""
    body = event.get("body")

    if not body:
        return {}

    if event.get("isBase64Encoded"):
        import base64
        body = base64.b64decode(body).decode("utf-8")

    return json.loads(body, parse_float=Decimal)


def get_item_id(event):
    """Mengambil id dari path parameter."""
    return (event.get("pathParameters") or {}).get("id")


def create_item(event):
    """CREATE: menambahkan item baru."""
    data = get_body(event)

    if not data.get("name"):
        return response(400, {"message": "Field 'name' wajib diisi."})

    item = {
        "id": str(uuid.uuid4()),
        "name": data["name"],
        "description": data.get("description", ""),
        "createdAt": datetime.now(timezone.utc).isoformat()
    }

    table.put_item(Item=item)

    return response(201, {
        "message": "Data berhasil ditambahkan.",
        "data": item
    })


def read_all_items():
    """READ ALL: mengambil seluruh data, termasuk halaman Scan berikutnya."""
    items = []
    scan_kwargs = {}

    while True:
        result = table.scan(**scan_kwargs)
        items.extend(result.get("Items", []))

        last_key = result.get("LastEvaluatedKey")
        if not last_key:
            break

        scan_kwargs["ExclusiveStartKey"] = last_key

    return response(200, {
        "message": "Data berhasil diambil.",
        "count": len(items),
        "data": items
    })


def read_item_by_id(event):
    """READ BY ID: mengambil satu data berdasarkan id."""
    item_id = get_item_id(event)

    if not item_id:
        return response(400, {"message": "ID wajib disertakan."})

    result = table.get_item(Key={"id": item_id})
    item = result.get("Item")

    if not item:
        return response(404, {"message": "Data tidak ditemukan."})

    return response(200, {
        "message": "Data berhasil ditemukan.",
        "data": item
    })


def update_item(event):
    """UPDATE: memperbarui name dan/atau description."""
    item_id = get_item_id(event)

    if not item_id:
        return response(400, {"message": "ID wajib disertakan."})

    data = get_body(event)
    allowed_fields = ["name", "description"]

    updates = {
        field: data[field]
        for field in allowed_fields
        if field in data
    }

    if not updates:
        return response(400, {
            "message": "Isi minimal satu field: name atau description."
        })

    # Pastikan data memang sudah ada agar tidak membuat item baru.
    existing = table.get_item(Key={"id": item_id}).get("Item")
    if not existing:
        return response(404, {"message": "Data tidak ditemukan."})

    update_expression = "SET " + ", ".join(
        f"#{field} = :{field}" for field in updates
    )

    expression_names = {
        f"#{field}": field for field in updates
    }
    expression_values = {
        f":{field}": value for field, value in updates.items()
    }

    result = table.update_item(
        Key={"id": item_id},
        UpdateExpression=update_expression,
        ExpressionAttributeNames=expression_names,
        ExpressionAttributeValues=expression_values,
        ReturnValues="ALL_NEW"
    )

    return response(200, {
        "message": "Data berhasil diperbarui.",
        "data": result["Attributes"]
    })


def delete_item(event):
    """DELETE: menghapus data berdasarkan id."""
    item_id = get_item_id(event)

    if not item_id:
        return response(400, {"message": "ID wajib disertakan."})

    result = table.delete_item(
        Key={"id": item_id},
        ReturnValues="ALL_OLD"
    )

    deleted_item = result.get("Attributes")

    if not deleted_item:
        return response(404, {"message": "Data tidak ditemukan."})

    return response(200, {
        "message": "Data berhasil dihapus.",
        "data": deleted_item
    })


def lambda_handler(event, context):
    """Entry point Lambda: menentukan operasi dari HTTP method dan path."""
    method = event.get("httpMethod")

    # HTTP API payload format 2.0 menggunakan requestContext.http.method.
    if not method:
        method = (
            event.get("requestContext", {})
                 .get("http", {})
                 .get("method")
        )

    path = event.get("rawPath") or event.get("path", "")

    # Menghapus trailing slash, kecuali untuk root.
    if path != "/":
        path = path.rstrip("/")

    # Preflight CORS
    if method == "OPTIONS":
        return response(200, {"message": "OK"})

    try:
        if method == "POST" and path == "/items":
            return create_item(event)

        if method == "GET" and path == "/items":
            return read_all_items()

        if method == "GET" and path.startswith("/items/"):
            return read_item_by_id(event)

        if method == "PUT" and path.startswith("/items/"):
            return update_item(event)

        if method == "DELETE" and path.startswith("/items/"):
            return delete_item(event)

        return response(404, {"message": "Endpoint tidak ditemukan."})

    except json.JSONDecodeError:
        return response(400, {"message": "Format JSON tidak valid."})

    except Exception as error:
        print(f"Error: {str(error)}")
        return response(500, {"message": "Terjadi kesalahan pada server."})