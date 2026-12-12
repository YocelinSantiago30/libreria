# Librería

Proyecto de Django 5.2 con PostgreSQL 18 en Docker, de la materia Desarrollo Web Full Stack 2.

## Arrancar el proyecto desde cero

1. Clona el repositorio en una carpeta nueva y entra en ella:

       git clone https://github.com/YocelinSantiago30/libreria.git
       cd libreria

2. Copia el ejemplo de variables de entorno:

       cp .env.ejemplo .env

3. Genera una clave secreta y pégala después de `SECRET_KEY=` en el `.env`:

       python3 -c "import secrets; print(secrets.token_urlsafe(50))"

4. Opcional: llena las llaves de los proveedores sociales que quieras usar.
   Si dejas vacío un `CLIENT_ID`, ese botón no aparece.
   Para enviar correos reales con OCI, descomenta las líneas `EMAIL_*` y llénalas.
   La contraseña SMTP va entre comillas simples porque puede tener `$`.

5. Opcional: cambia `PUERTO` si el 8000 está ocupado.

6. Levanta los contenedores y aplica las migraciones:

       docker compose up -d --build
       docker compose exec web python manage.py migrate

7. Crea un superusuario y marca su correo como verificado en
   Admin › Direcciones de correo electrónico:

       docker compose exec web python manage.py createsuperuser

8. Abre http://127.0.0.1:8000 (o el puerto que pusiste en `PUERTO`).

9. Corre las pruebas:

       docker compose exec web python manage.py test

## Notas

- Nunca subas el `.env`: está en `.gitignore` y en `.dockerignore`.
- Cada vez que cambies el `.env`, ejecuta `docker compose up -d`; `restart` no lo vuelve a leer.
- `POSTGRES_PASSWORD` solo se usa la primera vez que se crea el volumen de la base.
- En Rocky Linux con SELinux, el volumen del código usa `:Z`.
- Los archivos que crea el contenedor quedan a nombre de root; corrígelo con `sudo chown -R $USER:$USER .`.
