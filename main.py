from fastapi import FastAPI
from fastapi import HTTPException
from pydantic import BaseModel
from fastapi.encoders import jsonable_encoder
from mysql.connector import pooling
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.responses import StreamingResponse
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
import io
import os
from datetime import datetime

# Configuración del pool de conexiones a MySQL
dbconfig = {
    "host": os.getenv("MYSQLHOST", "caboose.proxy.rlwy.net"),
    "user": os.getenv("MYSQLUSER", "root"),
    "password": os.getenv("MYSQLPASSWORD", ""),
    "database": os.getenv("MYSQLDATABASE", "railway"),
    "port": int(os.getenv("MYSQLPORT", "28182")),
    "connection_timeout": 10
}

# Crear un pool de conexiones con un tamaño máximo de 5 conexiones
connection_pool = pooling.MySQLConnectionPool(pool_name="mypool", pool_size=5, **dbconfig)

app = FastAPI()

# Permitir solicitudes CORS desde cualquier origen
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Función para obtener una conexión del pool
def obtener_conexion():
    return connection_pool.get_connection()

class LoginData(BaseModel):
    correo: str
    clave: str
    tipo_usuario: str

class Usuario(BaseModel):
    nombre: str
    correo: str
    clave: str
    tipo_usuario: str
    apartamento: str
    torre: str
    num_identificacion: str

class PQR(BaseModel):
    id_usuario: int
    tipo: str
    descripcion: str
    archivo_adjunto: str
    fecha_creacion: str
    estado: str
    respuesta_admin: str

@app.post("/login")
def login(data: LoginData):
    try:
        connection = obtener_conexion()
        cursor = connection.cursor()
        query = "SELECT * FROM usuarios WHERE correo=%s AND clave=%s AND tipo_usuario=%s"
        cursor.execute(query, (data.correo, data.clave, data.tipo_usuario))
        usuario = cursor.fetchone()
        cursor.close()
        connection.close()

        if usuario:
            return {"success": True, "id": usuario[0], "nombre": usuario[1], "rol": usuario[4]}
        else:
            return {"success": False, "mensaje": "Usuario o contraseña incorrectos"}
    except Exception as e:
        return {"success": False, "mensaje": str(e)}

@app.get("/usuarios")
def obtener_usuarios():
    try:
        connection = obtener_conexion()
        cursor = connection.cursor()
        cursor.execute("SELECT * FROM usuarios")
        resultado = cursor.fetchall()
        lista = []
        for fila in resultado:
            usuario = {
                "id": fila[0],
                "nombre": fila[1],
                "correo": fila[2],
                "clave": fila[3],
                "tipo_usuario": fila[4],
                "apartamento": fila[5],
                "torre": fila[6],
                "num_identificacion": fila[7]
            }
            lista.append(usuario)
        connection.close()
        return {"resultado": jsonable_encoder(lista)}
    except Exception as error:
        return {"error": str(error)}

@app.get("/usuarios/{id}")
def obtener_usuario_id(id: int):
    try:
        connection = obtener_conexion()
        cursor = connection.cursor()
        cursor.execute("SELECT * FROM usuarios WHERE id = %s", (id,))
        fila = cursor.fetchone()
        connection.close()
        if fila:
            usuario = {
                "id": fila[0],
                "nombre": fila[1],
                "correo": fila[2],
                "clave": fila[3],
                "tipo_usuario": fila[4],
                "apartamento": fila[5],
                "torre": fila[6],
                "num_identificacion": fila[7]
            }
            return {"resultado": jsonable_encoder(usuario)}
        else:
            return {"resultado": "Usuario no encontrado"}
    except Exception as error:
        return {"error": str(error)}

@app.post("/usuarios")
def insertar_usuario(u: Usuario):
    try:
        connection = obtener_conexion()
        cursor = connection.cursor()
        sql = "INSERT INTO usuarios (nombre, correo, clave, tipo_usuario, apartamento, torre, num_identificacion) VALUES (%s, %s, %s, %s, %s, %s, %s)"
        valores = (u.nombre, u.correo, u.clave, u.tipo_usuario, u.apartamento, u.torre, u.num_identificacion)
        cursor.execute(sql, valores)
        connection.commit()
        connection.close()
        return {"mensaje": "Usuario registrado correctamente"}
    except Exception as error:
        return {"error": str(error)}

@app.put("/usuarios/{id}")
def actualizar_usuario(id: int, u: Usuario):
    try:
        connection = obtener_conexion()
        cursor = connection.cursor()
        sql = """
            UPDATE usuarios SET
            nombre = %s,
            correo = %s,
            clave = %s,
            tipo_usuario = %s,
            apartamento = %s,
            torre = %s,
            num_identificacion = %s
            WHERE id = %s
        """
        valores = (u.nombre, u.correo, u.clave, u.tipo_usuario, u.apartamento, u.torre, u.num_identificacion, id)
        cursor.execute(sql, valores)
        connection.commit()
        connection.close()
        return {"mensaje": "Usuario actualizado correctamente"}
    except Exception as error:
        return {"error": str(error)}

@app.delete("/usuarios/{id}")
def eliminar_usuario(id: int):
    try:
        connection = obtener_conexion()
        cursor = connection.cursor()
        cursor.execute("DELETE FROM usuarios WHERE id = %s", (id,))
        connection.commit()
        connection.close()
        return {"mensaje": "Usuario eliminado correctamente"}
    except Exception as error:
        return {"error": str(error)}

@app.get("/pqrs")
def obtener_pqrs(id_usuario: int = None):
    try:
        connection = obtener_conexion()
        cursor = connection.cursor()

        if id_usuario is None:
            query = "SELECT * FROM pqr"
            cursor.execute(query)
        else:
            query = "SELECT * FROM pqr WHERE id_usuario = %s"
            cursor.execute(query, (id_usuario,))

        resultado = cursor.fetchall()
        lista = []
        for fila in resultado:
            pqr = {
                "id": fila[0],
                "id_usuario": fila[1],
                "tipo": fila[2],
                "descripcion": fila[3],
                "archivo_adjunto": fila[4],
                "fecha_creacion": str(fila[5]),
                "estado": fila[6],
                "respuesta_admin": fila[7]
            }
            lista.append(pqr)
        connection.close()
        return {"resultado": jsonable_encoder(lista)}
    except Exception as error:
        return {"resultado": str(error)}


@app.get("/pqrs/{id}")
def obtener_pqr_id(id: int):
    try:
        connection = obtener_conexion()
        cursor = connection.cursor()
        cursor.execute("SELECT * FROM pqr WHERE id = %s", (id,))
        resultado = cursor.fetchone()
        connection.close()
        if resultado:
            pqr = {
                "id": resultado[0],
                "id_usuario": resultado[1],
                "tipo": resultado[2],
                "descripcion": resultado[3],
                "archivo_adjunto": resultado[4],
                "fecha_creacion": str(resultado[5]),
                "estado": resultado[6],
                "respuesta_admin": resultado[7]
            }
            return {"resultado": jsonable_encoder(pqr)}
        return {"resultado": "No encontrada"}
    except Exception as error:
        return {"resultado": str(error)}

@app.post("/pqrs")
def crear_pqr(pqr: PQR):
    try:
        connection = obtener_conexion()
        cursor = connection.cursor()
        sql = """
            INSERT INTO pqr (id_usuario, tipo, descripcion, archivo_adjunto, fecha_creacion, estado, respuesta_admin)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """
        valores = (
            pqr.id_usuario,
            pqr.tipo,
            pqr.descripcion,
            pqr.archivo_adjunto,
            pqr.fecha_creacion,
            pqr.estado,
            pqr.respuesta_admin
        )
        cursor.execute(sql, valores)
        connection.commit()
        connection.close()
        return {"resultado": "PQR registrada"}
    except Exception as error:
        return {"resultado": str(error)}

@app.put("/pqrs/{id}")
def actualizar_pqr(id: int, pqr: PQR):
    try:
        connection = obtener_conexion()
        cursor = connection.cursor()
        sql = """
            UPDATE pqr
            SET id_usuario = %s,
                tipo = %s,
                descripcion = %s,
                archivo_adjunto = %s,
                fecha_creacion = %s,
                estado = %s,
                respuesta_admin = %s
            WHERE id = %s
        """
        valores = (
            pqr.id_usuario,
            pqr.tipo,
            pqr.descripcion,
            pqr.archivo_adjunto,
            pqr.fecha_creacion,
            pqr.estado,
            pqr.respuesta_admin,
            id
        )
        cursor.execute(sql, valores)
        connection.commit()
        connection.close()
        return {"resultado": "PQR actualizada"}
    except Exception as error:
        return {"resultado": str(error)}

@app.delete("/pqrs/{id}")
def eliminar_pqr(id: int):
    try:
        connection = obtener_conexion()
        cursor = connection.cursor()
        cursor.execute("DELETE FROM pqr WHERE id = %s", (id,))
        connection.commit()
        connection.close()
        return {"resultado": "PQR eliminada"}
    except Exception as error:
        return {"resultado": str(error)}

# --- FUNCION AUXILIAR PARA CREAR PDFs ---
def generar_pdf(titulo, datos):
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    c.setFont("Helvetica-Bold", 14)
    c.drawString(200, 750, titulo)

    c.setFont("Helvetica", 10)
    y = 720
    for pqr in datos:
        # Convierte None a string vacío
        pqr = [str(x) if x is not None else "" for x in pqr]
        linea = f"ID: {pqr[0]} | Usuario: {pqr[1]} | Tipo: {pqr[2]} | Estado: {pqr[6]} | Fecha: {pqr[5]} | Desc: {pqr[3]}"
        c.drawString(30, y, linea[:100])
        y -= 20
        if y < 50:
            c.showPage()
            y = 750
            c.setFont("Helvetica", 10)

    c.save()
    buffer.seek(0)
    return buffer

@app.get("/reportes/todos")
def reporte_todos():
    try:
        conn = obtener_conexion()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM pqr")
        datos = cursor.fetchall()
        cursor.close()
        conn.close()
        pdf = generar_pdf("Reporte: TODOS los PQRs", datos)
        return StreamingResponse(pdf, media_type="application/pdf", headers={"Content-Disposition": "inline; filename=reportes_todos.pdf"})
    except Exception as e:
        print("Error en /reportes/todos:", e)
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/reportes/estado/{estado}")
def reporte_estado(estado: str):
    try:
        conn = obtener_conexion()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM pqr WHERE estado = %s", (estado,))
        datos = cursor.fetchall()
        cursor.close()
        conn.close()
        pdf = generar_pdf(f"Reporte: PQRs Estado {estado}", datos)
        return StreamingResponse(pdf, media_type="application/pdf", headers={"Content-Disposition": f"inline; filename=reportes_estado_{estado}.pdf"})
    except Exception as e:
        print("Error en /reportes/estado:", e)
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/reportes/usuario/{id_usuario}")
def reporte_usuario(id_usuario: int):
    try:
        conn = obtener_conexion()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM pqr WHERE id_usuario = %s", (id_usuario,))
        datos = cursor.fetchall()
        cursor.close()
        conn.close()
        pdf = generar_pdf(f"Reporte: PQRs Usuario {id_usuario}", datos)
        return StreamingResponse(pdf, media_type="application/pdf", headers={"Content-Disposition": f"inline; filename=reportes_usuario_{id_usuario}.pdf"})
    except Exception as e:
        print("Error en /reportes/usuario:", e)
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/reportes/tipo/{tipo}")
def reporte_tipo(tipo: str):
    try:
        conn = obtener_conexion()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM pqr WHERE tipo = %s", (tipo,))
        datos = cursor.fetchall()
        cursor.close()
        conn.close()
        pdf = generar_pdf(f"Reporte: PQRs Tipo {tipo}", datos)
        return StreamingResponse(pdf, media_type="application/pdf", headers={"Content-Disposition": f"inline; filename=reportes_tipo_{tipo}.pdf"})
    except Exception as e:
        print("Error en /reportes/tipo:", e)
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/reportes/fechas")
def reporte_fechas(fecha_inicio: str, fecha_fin: str):
    try:
        conn = obtener_conexion()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM pqr WHERE fecha_creacion BETWEEN %s AND %s", (fecha_inicio, fecha_fin))
        datos = cursor.fetchall()
        cursor.close()
        conn.close()
        pdf = generar_pdf(f"Reporte: PQRs entre {fecha_inicio} y {fecha_fin}", datos)
        return StreamingResponse(pdf, media_type="application/pdf", headers={"Content-Disposition": f"inline; filename=reportes_fechas_{fecha_inicio}_{fecha_fin}.pdf"})
    except Exception as e:
        print("Error en /reportes/fechas:", e)
        raise HTTPException(status_code=500, detail=str(e))
