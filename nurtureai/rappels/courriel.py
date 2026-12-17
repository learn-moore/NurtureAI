"""File SMTP facultative pour une instance avec disque persistant partagé."""
from contextlib import contextmanager, closing
from email.message import EmailMessage
import hashlib
import hmac
import os
from pathlib import Path
import re
import secrets
import smtplib
import sqlite3
import ssl
import time


def configuration():
    return all(os.getenv("RAPPELS_" + k) for k in ("BASE", "SMTP", "COMPTE", "SECRET")) and Path(
        os.environ["RAPPELS_BASE"]).is_absolute()


@contextmanager
def transaction():
    if not configuration():
        raise ValueError("Service non configuré")
    with closing(sqlite3.connect(os.environ["RAPPELS_BASE"], timeout=10)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS activite (id INTEGER PRIMARY KEY, date INTEGER)")
        db.execute("CREATE TABLE IF NOT EXISTS codes (mail TEXT PRIMARY KEY, date INTEGER, empreinte TEXT, essais INTEGER)")
        db.execute("CREATE TABLE IF NOT EXISTS abonnements (mail TEXT PRIMARY KEY, jeton TEXT UNIQUE, fin INTEGER)")
        db.execute("CREATE TABLE IF NOT EXISTS file (jeton TEXT, ref TEXT, date INTEGER, etat TEXT, PRIMARY KEY(jeton,ref))")
        t = int(time.time())
        db.execute("DELETE FROM codes WHERE date<=?", (t-600,))
        db.execute("DELETE FROM abonnements WHERE fin<=?", (t,))
        db.execute("DELETE FROM file WHERE jeton NOT IN (SELECT jeton FROM abonnements)")
        yield db, t


def envoyer(mail, texte):
    message = EmailMessage()
    compte = os.environ["RAPPELS_COMPTE"]
    message["From"], message["To"] = compte, mail
    message["Subject"] = "Votre espace personnel"
    message.set_content(texte)
    with smtplib.SMTP_SSL(os.environ["RAPPELS_SMTP"], 465, timeout=8,
                          context=ssl.create_default_context()) as client:
        client.login(compte, os.environ["RAPPELS_SECRET"])
        client.send_message(message)


def empreinte(valeur):
    return hashlib.sha256(valeur.encode()).hexdigest()


def signature(mail, code):
    return hmac.digest(os.environ["RAPPELS_SECRET"].encode(), (mail + ":" + code).encode(), "sha256").hex()


def bilan(jeton):
    with transaction() as (db,t):
        if not db.execute("SELECT 1 FROM abonnements WHERE jeton=?", (jeton,)).fetchone():
            return None
        actif = db.execute("SELECT 1 FROM activite WHERE date>?", (t-180,)).fetchone()
        etats = db.execute("SELECT etat,count(*) FROM file WHERE jeton=? GROUP BY etat", (jeton,)).fetchall()
        return bool(actif), etats


def demander(mail):
    if len(mail) > 254 or not re.fullmatch(r"[a-zA-Z0-9._+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", mail):
        raise ValueError("Adresse invalide")
    code = str(secrets.randbelow(10**8)).zfill(8)
    with transaction() as (db, t):
        if db.execute("SELECT 1 FROM codes WHERE mail=? AND date>?", (mail,t-120)).fetchone():
            raise ValueError("Attendre deux minutes avant un nouvel envoi.")
        if db.execute("SELECT count(*) FROM codes").fetchone()[0] >= 50:
            raise ValueError("Limite temporaire atteinte.")
        db.execute("INSERT OR REPLACE INTO codes VALUES(?,?,?,5)", (mail,t,signature(mail, code)))
    envoyer(mail, f"Code de vérification valable dix minutes : {code}. Si vous n’avez rien demandé, ignorez ce message.")


def verifier(mail, code):
    with transaction() as (db, t):
        ligne = db.execute("SELECT empreinte FROM codes WHERE mail=? AND essais>0", (mail,)).fetchone()
        if not ligne or not secrets.compare_digest(ligne[0], signature(mail, code)):
            db.execute("UPDATE codes SET essais=essais-1 WHERE mail=?", (mail,))
            return None
        db.execute("DELETE FROM codes WHERE mail=?", (mail,))
        db.execute("DELETE FROM file WHERE jeton IN (SELECT jeton FROM abonnements WHERE mail=?)", (mail,))
        jeton = secrets.token_urlsafe(32)
        db.execute("INSERT OR REPLACE INTO abonnements VALUES(?,?,?)", (mail,jeton,t+1800))
        return jeton


def supprimer(jeton):
    with transaction() as (db, _):
        db.execute("DELETE FROM file WHERE jeton=?", (jeton,))
        db.execute("DELETE FROM abonnements WHERE jeton=?", (jeton,))


def programmer(jeton, plan):
    with transaction() as (db, t):
        if not db.execute("SELECT 1 FROM abonnements WHERE jeton=?", (jeton,)).fetchone():
            raise ValueError("Vérification expirée")
        db.execute("DELETE FROM file WHERE jeton=? AND etat='prévu'", (jeton,))
        lignes = [(jeton, ref, date) for ref,date in plan if t < date <= t+366*86400]
        if len(lignes) > 100:
            raise ValueError("Trop de rappels")
        db.executemany("INSERT OR IGNORE INTO file VALUES(?,?,?,'prévu')", lignes)
        fin = max([t+1800] + [date+86400 for _,_,date in lignes])
        db.execute("UPDATE abonnements SET fin=? WHERE jeton=?", (fin,jeton))
        return db.execute("SELECT count(*) FROM file WHERE jeton=? AND etat='prévu'", (jeton,)).fetchone()[0]


def traiter():
    """Réserver avant SMTP. Une interruption ne doit jamais provoquer de doublon."""
    with transaction() as (db,t):
        db.execute("INSERT OR REPLACE INTO activite VALUES(1,?)", (t,))
    while True:
        with transaction() as (db,t):
            db.execute("UPDATE file SET etat='expiré' WHERE etat='prévu' AND date<=?", (t-300,))
            ligne = db.execute("""SELECT jeton,ref,mail FROM file JOIN abonnements USING(jeton)
                                  WHERE etat='prévu' AND date<=? ORDER BY date LIMIT 1""", (t,)).fetchone()
            if not ligne:
                return
            jeton,ref,mail = ligne
            db.execute("UPDATE file SET etat='réservé' WHERE jeton=? AND ref=?", (jeton,ref))
        with transaction() as (db,_):
            if not db.execute("SELECT 1 FROM file WHERE jeton=? AND ref=? AND etat='réservé'", (jeton,ref)).fetchone():
                continue
            try:
                envoyer(mail, "Vous avez un rappel dans votre espace. Pour arrêter les rappels, ouvrez "
                        "Notifications puis Courriels dans l’application et vérifiez votre adresse.")
                etat = "accepté par SMTP"
            except (OSError, ValueError):
                etat = "échec"
            db.execute("UPDATE file SET etat=? WHERE jeton=? AND ref=?", (etat,jeton,ref))


if __name__ == "__main__":
    traiter()
