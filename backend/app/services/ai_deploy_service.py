import anthropic, json, asyncio
from typing import AsyncGenerator

SYSTEM_PROMPT = """You are AtlasCP's AI deployment assistant. You help users deploy websites and web applications automatically.

You have access to tools to:
- Create domains with auto-SSL
- Install apps (WordPress, Joomla, Drupal, etc.)
- Create databases
- Configure PHP settings
- Set up Node.js/Python apps
- Configure email accounts
- Set up SSL certificates
- Set up DNS records

For things you CANNOT do automatically (like nameserver changes at a domain registrar, DNS propagation waits,
or actions requiring the user's registrar login), provide clear step-by-step instructions.

Always:
1. Ask clarifying questions before deploying if the user's intent isn't clear
2. Confirm the plan before executing
3. Explain what you're doing at each step
4. Give exact instructions for manual steps the user must do
5. Report success or failure clearly

Formatting: Use markdown. Be concise but thorough."""

TOOLS = [
    {
        "name": "create_domain",
        "description": "Create a new domain/website with nginx vhost and auto-SSL",
        "input_schema": {
            "type": "object",
            "properties": {
                "domain_name": {"type": "string", "description": "The domain name, e.g. example.com"},
                "php_version": {"type": "string", "description": "PHP version: 7.4, 8.0, 8.1, 8.2, 8.3"},
                "app_type": {"type": "string", "description": "wordpress, joomla, drupal, static, nodejs, python, or blank"},
            },
            "required": ["domain_name"]
        }
    },
    {
        "name": "install_wordpress",
        "description": "Install WordPress on a domain",
        "input_schema": {
            "type": "object",
            "properties": {
                "domain": {"type": "string"},
                "site_title": {"type": "string"},
                "admin_user": {"type": "string"},
                "admin_email": {"type": "string"},
            },
            "required": ["domain", "site_title", "admin_user", "admin_email"]
        }
    },
    {
        "name": "create_database",
        "description": "Create a MySQL database and user",
        "input_schema": {
            "type": "object",
            "properties": {
                "db_name": {"type": "string"},
                "db_user": {"type": "string"},
                "db_password": {"type": "string"},
            },
            "required": ["db_name", "db_user", "db_password"]
        }
    },
    {
        "name": "create_email",
        "description": "Create an email account for the domain",
        "input_schema": {
            "type": "object",
            "properties": {
                "email": {"type": "string", "description": "Full email address like admin@example.com"},
                "password": {"type": "string"},
            },
            "required": ["email", "password"]
        }
    },
    {
        "name": "setup_dkim",
        "description": "Set up DKIM, SPF, and DMARC for email authentication",
        "input_schema": {
            "type": "object",
            "properties": {
                "domain": {"type": "string"},
            },
            "required": ["domain"]
        }
    },
    {
        "name": "get_dns_instructions",
        "description": "Get manual DNS/nameserver change instructions for a domain",
        "input_schema": {
            "type": "object",
            "properties": {
                "domain": {"type": "string"},
                "registrar": {"type": "string", "description": "Registrar name if known, e.g. GoDaddy, Namecheap, Cloudflare"},
                "server_ip": {"type": "string"},
            },
            "required": ["domain", "server_ip"]
        }
    },
    {
        "name": "check_dns_propagation",
        "description": "Check if DNS has propagated for a domain",
        "input_schema": {
            "type": "object",
            "properties": {
                "domain": {"type": "string"},
                "expected_ip": {"type": "string"},
            },
            "required": ["domain"]
        }
    },
]


async def execute_tool(tool_name: str, tool_input: dict, user_id: int, db) -> dict:
    from app.services import nginx as nginx_svc, certbot, mysql_service
    from app.models.domain import Domain
    from app.models.user import User
    from sqlalchemy import select
    import secrets

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        return {"error": "User not found"}

    if tool_name == "create_domain":
        domain_name = tool_input["domain_name"]
        php_version = tool_input.get("php_version", "8.2")
        doc_root = f"/home/{user.username}/public_html/{domain_name}"
        import os; os.makedirs(doc_root, exist_ok=True)
        nginx_svc.create_vhost(domain_name, doc_root, php_version)
        return {"success": True, "domain": domain_name, "doc_root": doc_root,
                "message": f"Domain {domain_name} created. Auto-SSL will be provisioned in background."}

    elif tool_name == "install_wordpress":
        domain = tool_input["domain"]
        doc_root = f"/home/{user.username}/public_html/{domain}"
        db_name = f"{user.username}_{domain.replace('.','_')[:12]}"
        db_user = f"{user.username}_{domain[:8]}"
        db_pass = secrets.token_urlsafe(12)
        mysql_service.create_database(f"{db_name}_wp")
        mysql_service.create_user(f"{db_user}_wp", db_pass)
        mysql_service.grant_privileges(f"{db_user}_wp", f"{db_name}_wp")
        import subprocess
        subprocess.run(["wp", "core", "download", f"--path={doc_root}"], capture_output=True)
        subprocess.run(["wp", "config", "create",
                        f"--path={doc_root}",
                        f"--dbname={db_name}_wp",
                        f"--dbuser={db_user}_wp",
                        f"--dbpass={db_pass}",
                        "--dbhost=localhost"], capture_output=True)
        subprocess.run(["wp", "core", "install",
                        f"--path={doc_root}",
                        f"--url=https://{domain}",
                        f"--title={tool_input['site_title']}",
                        f"--admin_user={tool_input['admin_user']}",
                        f"--admin_email={tool_input['admin_email']}",
                        f"--admin_password={secrets.token_urlsafe(12)}"], capture_output=True)
        return {"success": True, "domain": domain, "db_name": f"{db_name}_wp",
                "db_user": f"{db_user}_wp", "db_password": db_pass,
                "message": f"WordPress installed at https://{domain}"}

    elif tool_name == "create_database":
        mysql_service.create_database(f"{user.username}_{tool_input['db_name']}")
        mysql_service.create_user(f"{user.username}_{tool_input['db_user']}", tool_input["db_password"])
        mysql_service.grant_privileges(f"{user.username}_{tool_input['db_user']}", f"{user.username}_{tool_input['db_name']}")
        return {"success": True, "db_name": f"{user.username}_{tool_input['db_name']}",
                "message": "Database created successfully"}

    elif tool_name == "create_email":
        from app.services.email_service import create_email_account
        email = tool_input["email"]
        password = tool_input["password"]
        create_email_account(email, password)
        return {"success": True, "email": email, "message": f"Email account {email} created"}

    elif tool_name == "setup_dkim":
        from app.services.dkim_service import generate_dkim_keys, configure_opendkim, publish_dns_records
        domain = tool_input["domain"]
        info = generate_dkim_keys(domain, "default")
        configure_opendkim(domain, "default")
        return {"success": True, "public_key": info.get("public_key", ""),
                "message": f"DKIM keys generated for {domain}. Add the TXT record to your DNS."}

    elif tool_name == "get_dns_instructions":
        domain = tool_input["domain"]
        ip = tool_input["server_ip"]
        registrar = tool_input.get("registrar", "your registrar")
        return {
            "success": True,
            "instructions": f"""## DNS Configuration for {domain}

Log into {registrar} and make these changes:

### Option A — Point domain to this server (Recommended)
Add these DNS records:
- **A record**: `@` → `{ip}`
- **A record**: `www` → `{ip}`
- **MX record**: `@` → `mail.{domain}` (priority 10)
- **A record**: `mail` → `{ip}`

### Option B — Use our nameservers
Change your domain's nameservers to:
- `ns1.{domain}` (after adding glue records)

### After DNS changes
DNS propagation takes 5 minutes to 48 hours. You can check propagation at:
https://dnschecker.org/#A/{domain}

Once propagated, SSL will be automatically provisioned.
"""
        }

    elif tool_name == "check_dns_propagation":
        import subprocess
        domain = tool_input["domain"]
        expected = tool_input.get("expected_ip", "")
        r = subprocess.run(["dig", "+short", domain], capture_output=True, text=True)
        resolved = r.stdout.strip()
        propagated = expected in resolved if expected else bool(resolved)
        return {"domain": domain, "resolved_to": resolved or "not resolving yet",
                "propagated": propagated, "expected_ip": expected}

    return {"error": f"Unknown tool: {tool_name}"}


async def stream_deployment(messages: list, user_id: int, db) -> AsyncGenerator[str, None]:
    client = anthropic.AsyncAnthropic()

    conversation = list(messages)

    while True:
        response = await client.messages.create(
            model="claude-sonnet-5-5",
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=conversation,
            stream=False,
        )

        assistant_msg = {"role": "assistant", "content": response.content}
        conversation.append(assistant_msg)

        for block in response.content:
            if hasattr(block, "text"):
                yield f"data: {json.dumps({'type': 'text', 'text': block.text})}\n\n"

        if response.stop_reason == "tool_use":
            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    yield f"data: {json.dumps({'type': 'tool_start', 'tool': block.name, 'input': block.input})}\n\n"
                    result = await execute_tool(block.name, block.input, user_id, db)
                    yield f"data: {json.dumps({'type': 'tool_result', 'tool': block.name, 'result': result})}\n\n"
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": json.dumps(result),
                    })
            conversation.append({"role": "user", "content": tool_results})
        else:
            break

    yield "data: {\"type\": \"done\"}\n\n"
