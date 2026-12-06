# nginx in front of gunicorn, for Abilian SBE at sbe.example.com.
# The app sends its own security headers (CSP, X-Frame-Options,
# X-Content-Type-Options, Referrer-Policy): only HSTS and the
# permissions policy are added here.

server {
    listen 443 ssl;
    server_name sbe.example.com;

    # The largest file people will upload.
    client_max_body_size 100m;

    location / {
        proxy_pass http://localhost:8000;
        proxy_redirect off;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
        add_header Permissions-Policy "accelerometer=(), camera=(), geolocation=(), gyroscope=(), magnetometer=(), microphone=(), payment=(), usb=()";
    }

    ssl_certificate /etc/letsencrypt/live/sbe.example.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/sbe.example.com/privkey.pem;
}
