# -*- coding: utf-8 -*-
import contextlib
import hmac
import json
import os
import secrets
import socket
import sys
import threading

from .core import LONGUEURS, SEPARATEURS, codes, exemple, motif_simple, verify
from .details import traduire_detail
from .export import csv_texte, xlsx_octets
from .i18n import LANGUES, LANGUES_RTL, NOMS_LANGUES, TEXTES, texte
from .qr import qr_png, qr_zip
from .registry import reprendre_ancien_registre, vider_registre
from .ui.theme import (CHOIX_THEME, EFFETS, GLYPHES_POISSON, MAX_CODES_INTERFACE, POISSONS, PRESET_DEFAUT, PRESETS,
                       THEMES)

PAGE_WEB = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light dark"><title>ShintMikuji</title>
<style>
/*THEME*/
*{box-sizing:border-box}
html,body{margin:0;min-height:100%;background:var(--fond);color:var(--texte);font:15px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,Ubuntu,"Noto Sans","Noto Sans Arabic","Noto Sans Devanagari","Noto Sans CJK SC",sans-serif}
.mono,input.mono,#codes{font-family:ui-monospace,"Cascadia Mono",Consolas,"DejaVu Sans Mono",monospace}
.mono,input.mono{direction:ltr;unicode-bidi:isolate}
#aquarium{position:fixed;inset:0;width:100%;height:100%;display:block;z-index:0}
main{position:relative;z-index:1;max-width:820px;overflow-wrap:anywhere;margin:0 auto;padding:22px 16px 48px;transition:opacity .2s ease-out}
main.change{opacity:.35;transition:none}
.tete{display:flex;align-items:center;gap:14px;margin-bottom:16px}
h1{font-size:30px;line-height:1.1;margin:0;direction:ltr}
h1 b{color:var(--texte-doux)}
.sous{color:var(--texte-doux);margin:0;padding-top:2px}
h1,.sous{width:fit-content;background:var(--fond)}
.langue{position:relative;flex:none}
#btn-langue{display:flex;align-items:center;gap:7px;height:40px;padding:0 12px 0 9px;border-radius:6px;background:var(--carte);border:1px solid var(--ligne);font-weight:700;letter-spacing:.5px;transition:background .12s}
#btn-langue svg{width:22px;height:22px;display:block;color:var(--texte-doux)}
#menu-langue{position:absolute;top:46px;inset-inline-start:0;z-index:6;background:var(--carte);border:1px solid var(--bord);border-radius:8px;padding:6px;min-width:170px;display:none}
#menu-langue.ouvert{display:block;animation:apparait .12s ease-out}
@keyframes apparait{from{opacity:0;transform:translateY(-4px)}to{opacity:1;transform:none}}
#menu-langue button{display:flex;justify-content:space-between;gap:16px;width:100%;background:none;border:1px solid transparent;border-radius:6px;padding:6px 9px;text-align:start}
#menu-langue button.actif{border-color:var(--accent)}
#menu-langue small{color:var(--texte-doux);font-family:ui-monospace,Consolas,monospace}
.carte{background:var(--carte);border:1px solid var(--ligne);border-radius:8px;padding:16px;margin-bottom:14px}
.presets{display:grid;grid-template-columns:repeat(7,minmax(min-content,1fr));overflow-wrap:normal;gap:7px;margin-bottom:14px}
button{font:inherit;color:inherit;cursor:pointer}
#btn-langue:hover,.preset:hover,.bouton:hover,.segments button:hover,#codes button:hover,#menu-langue button:hover,.sous-menu button:hover{background:var(--survol)}
.preset{background:var(--carte);border:1px solid var(--ligne);border-radius:6px;padding:12px 10px;font-weight:600;font-size:14px;line-height:1.2;transition:border-color .12s,background .12s}
.preset.actif{border-color:var(--accent)}
.ligne{display:grid;grid-template-columns:110px 1fr;align-items:center;gap:10px;margin:8px 0}
.ligne>:first-child{color:var(--texte-doux)}
input,select{background:var(--carte);border:1px solid var(--bord);color:var(--texte);border-radius:6px;padding:9px 11px;font:inherit;min-width:0}
input:focus-visible,select:focus-visible,button:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.champs{display:flex;flex-wrap:wrap;gap:10px;align-items:flex-start}
.champs span{white-space:nowrap}
.champs input,.champs select{height:42px}
.champs label{display:flex;flex-direction:column;gap:4px;color:var(--texte-doux);font-size:13px}
#prefixe{width:150px;max-width:100%;font-size:16px}
#motif{width:260px;max-width:100%;font-size:16px}
.exemple{flex:1 1 190px;min-width:0;display:flex;flex-direction:column;gap:4px;font-size:13px;color:var(--texte-doux)}
.exemple output{font-style:italic;color:var(--texte-doux);font-size:17px;line-height:22px;min-height:42px;padding:10px 2px;overflow-wrap:anywhere}
.exemple output.erreur{color:var(--erreur);font-family:inherit;font-style:normal;font-size:14px;direction:inherit}
.segments{display:inline-flex;gap:4px;width:max-content;max-width:100%}
.segments button{flex:1 0 auto;background:var(--fond);border:1px solid var(--ligne);border-radius:6px;padding:8px 14px;transition:background .12s,border-color .12s}
.segments button.actif{background:var(--carte);border-color:var(--accent)}
.segments button:disabled{opacity:.45;cursor:default}
.nombre{display:flex;gap:12px;align-items:center;min-width:0}
.nombre input[type=number]{width:90px;text-align:center}
.nombre input[type=range]{flex:1;accent-color:var(--texte);padding:0;border:0;background:none}
#generer{display:block;width:100%;height:62px;border:0;border-radius:6px;margin:4px 0 14px;background:var(--texte);color:var(--sur-principal);font-weight:700;font-size:21px;transition:background .12s}
#generer:hover{background:var(--principal-survol)}
[aria-disabled=true]{opacity:.7;cursor:progress}
.resultats-tete{display:flex;gap:8px;align-items:center;margin-bottom:10px;flex-wrap:wrap}
.resultats-tete .info{flex:1;color:var(--texte-doux);min-width:160px}
.bouton{background:var(--carte);border:1px solid var(--ligne);border-radius:6px;padding:8px 13px;transition:background .12s}
a.bouton{display:inline-block;text-decoration:none;color:inherit;margin-top:4px}
.deroulant{position:relative}
.sous-menu{position:absolute;top:40px;inset-inline-end:0;z-index:6;background:var(--carte);border:1px solid var(--bord);border-radius:8px;padding:5px;min-width:200px;display:none}
.sous-menu.ouvert{display:block;animation:apparait .12s ease-out}
.sous-menu button{display:block;width:100%;text-align:start;background:none;border:0;border-radius:6px;padding:7px 10px}
.zone-codes{display:flex;gap:12px}
#codes{flex:1;list-style:none;margin:0;padding:0;max-height:46vh;overflow:auto;display:grid;font-size:15px;grid-template-columns:repeat(auto-fill,minmax(min(max(230px,var(--longueur,0)*1ch + 68px),100%),1fr));gap:6px;align-content:start}
#codes li{display:flex;gap:4px}
#codes button.code{flex:1;min-width:0;text-align:start;background:var(--carte);border:1px solid var(--ligne);border-radius:6px;padding:7px 10px;font-size:inherit;overflow-wrap:anywhere;transition:background .1s}
#codes button.qr{flex:none;width:38px;background:var(--carte);border:1px solid var(--ligne);border-radius:6px;color:var(--texte-doux);font-size:11px;font-weight:700;transition:background .1s}
#codes button.copie{border-color:var(--succes);color:var(--succes)}
#codes li.cascade{animation:entree 90ms ease-out both}
@keyframes entree{from{opacity:0;transform:translateY(5px)}to{opacity:1;transform:none}}
#billet{display:none;flex:none;width:210px;text-align:center}
#billet.visible{display:block}
#billet img{width:200px;height:200px;image-rendering:pixelated;border-radius:6px;background:#fff}
#billet p{margin:6px 0;overflow-wrap:anywhere}
.repli{display:grid;grid-template-rows:0fr;visibility:hidden;padding:0 16px;margin-top:-6px;border-color:transparent;background:none;transition:grid-template-rows .15s ease-out}
.repli>div{overflow:hidden;min-width:0;min-height:0}
.repli.ouvert{grid-template-rows:1fr;visibility:visible;padding:6px 16px 16px;border-color:var(--ligne);background:var(--carte)}
.repli h3{font-size:14px;margin:14px 0 6px;color:var(--texte-doux);font-weight:600}
.option{display:flex;flex-wrap:wrap;align-items:center;gap:9px;margin:9px 0}
label.option:has(input[type=checkbox]){flex-wrap:nowrap}
.option input[type=checkbox]+label{max-width:calc(100% - 27px)}
.option input[type=checkbox]{flex:none;width:18px;height:18px;accent-color:var(--accent)}
.option input[type=number]{width:90px}
#verifier{width:230px;max-width:100%}
#resultat-verif{font-weight:600;color:var(--erreur)}
#resultat-verif.valide{color:var(--succes)}
.lien{background:none;border:0;color:var(--accent);padding:0;text-decoration:underline;text-underline-offset:3px}
#sources{width:100%;border-collapse:collapse;font-size:13px}
#sources td{padding:3px 6px;border-top:1px solid var(--ligne);vertical-align:top;overflow-wrap:anywhere}
#sources td.ok{color:var(--succes);white-space:nowrap}#sources td.echec{color:var(--erreur);white-space:nowrap}
#sources td.mono{unicode-bidi:plaintext}
#sources td.cat{font-weight:600;padding-top:9px}
.note{color:var(--texte-doux);font-size:13px}
#fenetre-qr{padding:0;border:0;background:none;color:inherit;width:min(360px,100vw - 20px);max-width:none;max-height:calc(100vh - 20px);overflow:auto}
#fenetre-qr[open]{animation:apparait .12s ease-out}
#fenetre-qr::backdrop{background:var(--voile)}
#fenetre-qr .carte{text-align:center;margin:0;overflow-wrap:anywhere}
#fenetre-qr h3{margin:0 0 6px}
#fenetre-qr p{margin:8px 0}
#fenetre-qr img{width:min(300px,100%,max(130px,100vh - 190px));aspect-ratio:1;image-rendering:pixelated;border-radius:6px;background:#fff;display:block;margin:0 auto}
#fenetre-qr .actions{display:flex;flex-wrap:wrap;gap:8px;justify-content:center}
.erreur-qr{color:var(--erreur)}
.toast{position:fixed;left:50%;bottom:22px;width:max-content;max-width:calc(100vw - 20px);overflow-wrap:anywhere;transform:translate(-50%,calc(100% + 40px));background:var(--carte);border:1px solid var(--succes);color:var(--succes);padding:9px 18px;border-radius:8px;z-index:9;transition:transform .15s ease-out;pointer-events:none}
.toast.visible{transform:translate(-50%,0)}
.toast.erreur{border-color:var(--erreur);color:var(--erreur)}
[hidden]{display:none!important}
body.sans-effets *,body.sans-effets *::before,body.sans-effets *::after{animation:none!important;transition:none!important}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}
@media (max-width:700px){.presets{grid-template-columns:repeat(2,minmax(min-content,1fr))}.ligne{grid-template-columns:minmax(0,1fr)}.zone-codes{flex-direction:column}#billet{width:auto}.resultats-tete{position:relative}.deroulant{position:static}.sous-menu{top:100%;inset-inline:0}.segments{flex-wrap:wrap}h1{font-size:min(30px,8vw)}}
</style>
<script id="theme-garde">try {
  for (const cle of ["theme", "langue", "effets", "chaos"]) {
    const ancien = localStorage.getItem("chaosdigits." + cle);
    if (ancien === null) continue;
    if (localStorage.getItem("shintmikuji." + cle) === null) localStorage.setItem("shintmikuji." + cle, ancien);
    localStorage.removeItem("chaosdigits." + cle);
  }
  document.documentElement.dataset.theme = localStorage.getItem("shintmikuji.theme"); } catch (e) { }</script></head>
<body>
<canvas id="aquarium" aria-hidden="true"></canvas>
<main id="principal">
<div class="tete">
<div class="langue"><button id="btn-langue" type="button" aria-haspopup="true" aria-expanded="false"><span id="globe"></span><span id="code-langue">EN</span></button>
<div id="menu-langue" role="menu" aria-labelledby="btn-langue"></div></div>
<div><h1>Chaos<b>Digits</b></h1><p class="sous" data-t="app_sous"></p></div>
</div>
<div class="presets" id="presets"></div>
<section class="carte">
<div class="champs" id="champs-simples">
<label><span data-t="prefix"></span><input id="prefixe" class="mono" spellcheck="false" autocomplete="off" maxlength="40"></label>
<label><span data-t="separator"></span><select id="separateur"></select></label>
<label id="bloc-longueur"><span data-t="length"></span><select id="longueur"></select></label>
<label id="bloc-mots" hidden><span data-t="words"></span><select id="mots"><option>2</option><option>3</option></select></label>
<div class="exemple"><span data-t="example"></span><output id="exemple" class="mono"></output></div>
</div>
<div class="champs" id="champs-motif" hidden>
<label><span data-t="pattern"></span><input id="motif" class="mono" spellcheck="false" autocomplete="off" maxlength="200"></label>
<div class="exemple"><span data-t="example"></span><output id="exemple-motif" class="mono"></output></div>
</div>
<p class="note" id="aide-motif" data-t="custom_hint" hidden></p>
<div class="ligne" id="ligne-types"><span data-t="characters"></span><div class="segments" id="types"></div></div>
<div class="ligne"><label for="nombre" id="nom-nombre" data-t="how_many"></label><span class="nombre"><input id="nombre" type="number" min="1" value="10"><input id="curseur" type="range" min="1" value="10" aria-labelledby="nom-nombre"></span></div>
</section>
<button id="generer" data-t="generate"></button>
<section class="carte">
<div class="resultats-tete"><span class="info" id="info" role="status"></span>
<button class="bouton" id="tout" data-t="copy_all"></button>
<div class="deroulant"><button class="bouton" id="btn-enregistrer" aria-haspopup="true" aria-expanded="false"></button>
<div class="sous-menu" id="menu-enregistrer" role="menu" aria-labelledby="btn-enregistrer"><button role="menuitem" data-t="save_txt" data-format="txt"></button><button role="menuitem" data-t="save_xlsx" data-format="xlsx"></button><button role="menuitem" data-t="save_csv" data-format="csv"></button><button role="menuitem" data-t="save_zip" data-format="zip"></button></div></div>
<button class="bouton" id="btn-options" aria-expanded="false"></button>
<button class="bouton" id="btn-details" aria-expanded="false"></button></div>
<div class="zone-codes"><ul id="codes"></ul>
<div id="billet"><img id="billet-img" alt=""><p class="erreur-qr" id="billet-erreur" role="alert"></p><p class="mono" id="billet-code"></p><a class="bouton" id="billet-png" data-t="save_png" download></a></div></div>
</section>
<section class="carte repli" id="options"><div>
<label class="option"><input type="checkbox" id="opt-filtre" checked><span data-t="opt_filter"></span></label>
<label class="option"><input type="checkbox" id="opt-controle"><span data-t="opt_check"></span></label>
<div class="option"><input type="checkbox" id="opt-unique"><label for="opt-unique" data-t="opt_unique"></label><button class="bouton" id="vider" data-t="clear_registry"></button></div>
<label class="option"><span data-t="start_at"></span><input type="number" id="debut" min="0" value="1"></label>
<div class="option"><label for="verifier" data-t="verify"></label><input id="verifier" class="mono" spellcheck="false" autocomplete="off" maxlength="300"><output id="resultat-verif"></output></div>
<div class="option"><button class="lien" id="lien-motif"></button></div>
</div></section>
<section class="carte repli" id="details"><div>
<h3 data-t="effects"></h3>
<div class="segments" id="effets"></div>
<p class="note" id="note-effets"></p>
<h3 data-t="theme"></h3>
<div class="segments" id="themes"></div>
<label class="option"><input type="checkbox" id="opt-chaos"><span data-t="chaos_mode"></span></label>
<p class="note" data-t="chaos_note"></p>
<h3 data-t="sources"></h3>
<p class="note" id="bilan"></p>
<table id="sources"></table>
</div></section>
</main>
<dialog id="fenetre-qr" aria-labelledby="titre-qr"><div class="carte"><h3 id="titre-qr" data-t="qr_title"></h3><img id="qr-img" alt=""><p class="erreur-qr" id="qr-erreur" role="alert"></p><p class="mono" id="qr-code"></p>
<div class="actions"><a class="bouton" id="qr-png" data-t="save_png" download></a><button class="bouton" id="qr-fermer" data-t="close"></button></div></div></dialog>
<div class="toast" id="toast" role="status" aria-live="polite"></div>
<script>
"use strict";
const C = /*CONFIG*/null;
const $ = s => document.querySelector(s);
const TYPES = [["type_digits", "chiffres"], ["type_letters", "lettres"], ["type_alnum", "alnum"]];
const THEMES = [["theme_system", "systeme"], ["theme_light", "clair"], ["theme_dark", "sombre"]];
const EFFETS = [["eff_full", "complets"], ["eff_light", "legers"], ["eff_none", "aucun"]];
let lang = "en", alphabet = "alnum", genre = "simple", personnalise = false, liste = [], selection = 0;
let minuteurExemple = 0, minuteurToast = 0, minuteurVerif = 0, numeroExemple = 0, numeroVerif = 0;
const t = (cle, v) => { let s = (C.textes[lang] || C.textes.en)[cle] ?? C.textes.en[cle] ?? cle; for (const k in v || {}) s = s.split("{" + k + "}").join(v[k]); return s; };

function globe() {
  const e = document.createElement("span");
  e.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true">' +
    '<circle cx="12" cy="12" r="9.5"/><ellipse cx="12" cy="12" rx="4.2" ry="9.5"/>' +
    '<path d="M2.8 8.5h18.4M2.8 15.5h18.4M12 2.5v19"/></svg>';
  return e.firstChild;
}
function segments(conteneur, options, rappel) {
  conteneur.textContent = "";
  for (const [cle, valeur] of options) {
    const b = document.createElement("button");
    b.type = "button"; b.dataset.t = cle; b.dataset.valeur = valeur;
    b.addEventListener("click", () => rappel(valeur));
    conteneur.appendChild(b);
  }
}
function activer(conteneur, valeur) {
  for (const b of conteneur.children) presser(b, b.dataset.valeur === valeur);
}
function presser(bouton, actif) {
  bouton.classList.toggle("actif", actif);
  bouton.setAttribute("aria-pressed", String(actif));
}
async function occuper(bouton, action) {
  if (bouton.getAttribute("aria-disabled") === "true") return;
  bouton.setAttribute("aria-disabled", "true");
  try { await action(); } catch (e) { toast(e.message, true); } finally { bouton.removeAttribute("aria-disabled"); }
}
function menu(bouton, liste) {
  const ouvrir = ouvert => { liste.classList.toggle("ouvert", ouvert); bouton.setAttribute("aria-expanded", String(ouvert)); };
  const estOuvert = () => liste.classList.contains("ouvert");
  bouton.addEventListener("click", () => {
    ouvrir(!estOuvert());
    if (estOuvert()) (liste.querySelector("[aria-checked=true]") || liste.firstElementChild).focus();
  });
  liste.addEventListener("click", () => { ouvrir(false); bouton.focus(); });
  liste.addEventListener("keydown", e => {
    const b = [...liste.children], i = b.indexOf(document.activeElement);
    const cible = {ArrowDown: b[(i + 1) % b.length], ArrowUp: b[(i || b.length) - 1], Home: b[0], End: b[b.length - 1]}[e.key];
    if (cible) { e.preventDefault(); cible.focus(); }
    if (e.key === "Tab") ouvrir(false);
  });
  document.addEventListener("keydown", e => { if (e.key === "Escape" && estOuvert()) { ouvrir(false); bouton.focus(); } });
  document.addEventListener("click", e => { if (!liste.contains(e.target) && !bouton.contains(e.target)) ouvrir(false); });
}
function toast(texte, erreur, garder) {
  const e = $("#toast");
  e.textContent = texte; e.classList.toggle("erreur", !!erreur); e.classList.add("visible");
  clearTimeout(minuteurToast);
  if (!garder) minuteurToast = setTimeout(() => e.classList.remove("visible"), erreur ? 3500 : 1500);
}
async function demander(chemin, options) {
  let r;
  try { r = await fetch(chemin, options); } catch (e) { throw new Error(t("server_stopped")); }
  if (!r.ok) { let m = "HTTP " + r.status; try { m = (await r.json()).erreur || m; } catch (e) { } throw new Error(m); }
  return r;
}
async function poster(chemin, corps, brut) {
  const r = await demander(chemin, {method: "POST", headers: {"Content-Type": "application/json"},
    body: JSON.stringify(Object.assign({lang}, corps))});
  return brut ? r.blob() : r.json();
}
function chaosCoche() { return $("#opt-chaos").checked && !$("#opt-chaos").disabled; }
function lireDebut() {
  const v = $("#debut").value.trim();
  return /^\d+$/.test(v) ? +v : 1;
}
function reglages() {
  const o = {check: $("#opt-controle").checked, start: lireDebut(), chaos: chaosCoche()};
  if (genre === "memorable") return Object.assign(o, {memorable: true, motif: $("#prefixe").value, sep: $("#separateur").value, words: +$("#mots").value});
  if (personnalise) return Object.assign(o, {motif: $("#motif").value, alphabet});
  return Object.assign(o, {prefixe: $("#prefixe").value, sep: $("#separateur").value, longueur: +$("#longueur").value, alphabet});
}
function traduire() {
  document.documentElement.lang = lang;
  document.documentElement.dir = C.rtl.includes(lang) ? "rtl" : "ltr";
  for (const e of document.querySelectorAll("[data-t]")) e.textContent = t(e.dataset.t);
  $("#code-langue").textContent = lang.toUpperCase();
  for (const b of $("#menu-langue").children) {
    b.classList.toggle("actif", b.dataset.valeur === lang);
    b.setAttribute("aria-checked", String(b.dataset.valeur === lang));
  }
  [...$("#presets").children].forEach((b, i) => { b.textContent = t("preset_" + C.presets[i][0]); });
  const sep = $("#separateur"), choix = sep.value;
  sep.textContent = "";
  for (const s of C.separateurs) sep.add(new Option(s === "" ? t("sep_none") : s === " " ? t("sep_space") : s, s));
  sep.value = choix;
  $("#btn-enregistrer").textContent = t("save") + " ▾";
  $("#btn-options").textContent = t("options") + ($("#options").classList.contains("ouvert") ? " ▾" : " ▸");
  $("#btn-details").textContent = t("details") + ($("#details").classList.contains("ouvert") ? " ▾" : " ▸");
  $("#lien-motif").textContent = personnalise ? t("simple_fields") : t("custom_pattern");
  $("#info").textContent = liste.length ? t(liste.length > 1 ? "ready_many" : "ready_one", {n: liste.length}) : t("click_generate");
  $("#nombre").title = $("#curseur").title = t("how_many");
  $("#btn-langue").title = t("language");
  for (const b of document.querySelectorAll("#codes button.qr")) nommerQr(b, liste[b.dataset.i]);
  if (Aquarium.mode() === "aucun" && C.effets === "aucun") $("#note-effets").textContent = t("effects_forced");
  reglageChange();
  Aquarium.redessiner();
  if ($("#details").classList.contains("ouvert")) chargerEtat();
}
function choisirLangue(l, anime) {
  lang = l;
  try { localStorage.setItem("shintmikuji.langue", l); } catch (e) { }
  if (anime && Aquarium.mode() !== "aucun") { const m = $("#principal"); m.classList.add("change"); void m.offsetWidth; requestAnimationFrame(() => m.classList.remove("change")); }
  traduire();
}
function appliquerPreset(p) {
  genre = p[5]; personnalise = false;
  $("#prefixe").value = p[1]; $("#separateur").value = p[2];
  if (genre === "memorable") $("#mots").value = String(p[3]); else { $("#longueur").value = String(p[3]); alphabet = p[4]; }
  reglageChange();
}
function reglageChange() {
  const memo = genre === "memorable";
  $("#champs-simples").hidden = personnalise; $("#champs-motif").hidden = !personnalise; $("#aide-motif").hidden = !personnalise;
  $("#bloc-longueur").hidden = memo; $("#bloc-mots").hidden = !memo;
  for (const b of $("#types").children) b.disabled = memo;
  activer($("#types"), memo ? "" : alphabet);
  $("#lien-motif").textContent = personnalise ? t("simple_fields") : t("custom_pattern");
  montrerBillet(selection);
  [...$("#presets").children].forEach((b, i) => {
    const p = C.presets[i], memoP = p[5] === "memorable";
    presser(b, !personnalise && p[5] === genre && $("#prefixe").value === p[1] && $("#separateur").value === p[2]
      && (memoP ? $("#mots").value === String(p[3]) : $("#longueur").value === String(p[3]) && alphabet === p[4]));
  });
  clearTimeout(minuteurExemple);
  minuteurExemple = setTimeout(async () => {
    const numero = ++numeroExemple, sortie = personnalise ? $("#exemple-motif") : $("#exemple");
    try { const d = await poster("api/exemple", reglages()); if (numero === numeroExemple) { sortie.textContent = d.exemple; sortie.classList.remove("erreur"); } }
    catch (e) { if (numero === numeroExemple) { sortie.textContent = e.message; sortie.classList.add("erreur"); } }
  }, 60);
  verifier();
}
function lireNombre() {
  const v = $("#nombre").value.trim();
  return /^\d+$/.test(v) && +v >= 1 && +v <= C.max ? +v : null;
}
async function copier(texte) {
  try { await navigator.clipboard.writeText(texte); return; } catch (e) { }
  const zone = document.createElement("textarea");
  zone.value = texte; zone.style.position = "fixed"; zone.style.opacity = "0";
  document.body.appendChild(zone); zone.select(); document.execCommand("copy"); zone.remove();
}
const urlQr = c => "api/qr?lang=" + lang + "&code=" + encodeURIComponent(c);
const nomQr = c => (c.replace(/[^A-Za-z0-9._-]+/g, "_").replace(/^[._]+|[._]+$/g, "") || "code") + ".png";
function montrerBillet(i) {
  selection = i;
  if (genre !== "ticket" || !liste.length) { $("#billet").classList.remove("visible"); return; }
  montrerQr("billet", liste[i]);
  $("#billet").classList.add("visible");
}
const nommerQr = (e, c) => { e.textContent = t("qr"); e.title = t("qr_title"); e.setAttribute("aria-label", t("qr_title") + " : " + c); };
function montrerQr(ou, c) {
  const image = $(`#${ou}-img`), lien = $(`#${ou}-png`), erreur = $(`#${ou}-erreur`), adresse = urlQr(c);
  image.alt = t("qr_title") + " : " + c;
  if (image.getAttribute("src") === adresse) return;
  image.hidden = lien.hidden = false; erreur.textContent = "";
  image.onerror = async () => {
    let message = "";
    try { await demander(adresse); } catch (e) { message = e.message; }
    if (image.getAttribute("src") !== adresse) return;
    image.hidden = lien.hidden = true; erreur.textContent = message;
  };
  image.src = lien.href = adresse; lien.download = nomQr(c);
  $(`#${ou}-code`).textContent = c;
}
function afficher(codes) {
  const ul = $("#codes"), morceau = document.createDocumentFragment();
  const cascade = Aquarium.mode() !== "aucun";
  ul.textContent = "";
  ul.style.setProperty("--longueur", Math.max(...codes.map(c => c.length)));
  codes.forEach((c, i) => {
    const li = document.createElement("li"), b = document.createElement("button"), q = document.createElement("button");
    b.type = q.type = "button"; b.className = "code mono"; b.textContent = c; b.dataset.i = q.dataset.i = i;
    q.className = "qr"; nommerQr(q, c);
    if (cascade && i < 40) { li.className = "cascade"; li.style.animationDelay = Math.min(i, 15) * 3 + "ms"; }
    li.append(b, q); morceau.appendChild(li);
  });
  ul.appendChild(morceau);
  montrerBillet(0);
}
async function generer() {
  const n = lireNombre();
  if (n === null) { toast(t("count_error", {max: C.max}), true); return; }
  const corps = Object.assign(reglages(), {n, safe: $("#opt-filtre").checked, unique: $("#opt-unique").checked});
  liste = (await poster("api/codes", corps)).codes;
  afficher(liste);
  $("#info").textContent = t(n > 1 ? "ready_many" : "ready_one", {n});
  if ($("#details").classList.contains("ouvert")) setTimeout(chargerEtat, 400);
}
function telecharger(blob, nom) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob); a.download = nom; document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 2000);
  toast(t("saved", {file: nom}));
}
async function enregistrer(format) {
  if (!liste.length) { toast(t("nothing_save"), true); return; }
  if (format === "txt") { telecharger(new Blob([liste.join("\n") + "\n"], {type: "text/plain"}), "codes.txt"); return; }
  await occuper($("#btn-enregistrer"), async () => {
    toast(t("saving"), false, true);
    telecharger(await poster("api/" + format, {codes: liste}, true), format === "zip" ? "qr-codes.zip" : "codes." + format);
  });
}
function ouvrirQr(i) {
  montrerQr("qr", liste[i]);
  $("#fenetre-qr").showModal(); $("#qr-fermer").focus();
}
function verifier() {
  clearTimeout(minuteurVerif);
  const v = $("#verifier").value.trim(), sortie = $("#resultat-verif"), numero = ++numeroVerif;
  if (!v) { sortie.textContent = ""; return; }
  minuteurVerif = setTimeout(async () => {
    let valide = null;
    try { valide = (await poster("api/verifier", {code: v, alphabet, memorable: genre === "memorable", prefixe: $("#prefixe").value})).valide; } catch (e) { }
    if (numero !== numeroVerif) return;
    sortie.textContent = valide === null ? "" : t(valide ? "valid" : "invalid");
    sortie.classList.toggle("valide", !!valide);
  }, 120);
}
async function chargerEtat() {
  const table = $("#sources");
  if (!chaosCoche()) {
    table.textContent = "";
    $("#bilan").textContent = t(C.distant ? "chaos_remote_off" : "secure_summary");
    return;
  }
  try {
    await poster("api/recolter", {chaos: true});
    let d;
    while (!(d = await (await demander("api/etat?lang=" + lang)).json()).pret) {
      $("#bilan").textContent = t("harvesting");
      await new Promise(suite => setTimeout(suite, 500));
    }
    if (!chaosCoche()) return;
    if (d.echec) { table.textContent = ""; $("#bilan").textContent = t("harvest_failed"); return; }
    $("#bilan").textContent = t("web_summary", {system: d.systeme, ok: d.ok, fail: d.total - d.ok, total: d.total, bytes: d.octets});
    table.textContent = ""; let cat = "";
    for (const [cle, categorie, statut, resume] of d.sources) {
      if (categorie !== cat) { cat = categorie; const r = table.insertRow(), c = r.insertCell(); c.colSpan = 3; c.className = "cat"; c.textContent = t("cat_" + cat); }
      const r = table.insertRow(), a = r.insertCell(), b = r.insertCell(), c = r.insertCell();
      a.textContent = t("src_" + cle); b.textContent = t(statut === "ok" ? "status_ok" : "status_fail"); b.className = statut; c.textContent = resume; c.className = "note mono";
    }
  } catch (e) { $("#bilan").textContent = e.message; }
}
function basculer(nom) {
  for (const cle of ["options", "details"]) {
    const ouvert = $("#" + cle).classList.toggle("ouvert", cle === nom && !$("#" + cle).classList.contains("ouvert"));
    $("#btn-" + cle).textContent = t(cle) + (ouvert ? " ▾" : " ▸");
    $("#btn-" + cle).setAttribute("aria-expanded", String(ouvert));
    if (ouvert && cle === "details") chargerEtat();
  }
}

const Aquarium = (() => {
  const toile = $("#aquarium"), g = toile.getContext("2d", {alpha: false});
  const POLICE = '14px ui-monospace,"Cascadia Mono",Consolas,"DejaVu Sans Mono",monospace', HC = 17;
  let T, teintes, cw = 8, k = 2, cols = 0, rows = 0, haut = 0, mode = "aucun", poissons = [], bulles = [], avant = new Map();
  let temps = 0, dernier = 0, actif = false, lents = 0, ident = 0;

  function fondCase(c, r) {
    if (c % 16 === 0 && r % 8 === 0) return ["+", T.grille_forte, T.fond];
    if (c % 4 === 0 && r % 2 === 0) return ["·", T.grille, T.fond];
    return ["", "", T.fond];
  }
  function peindre(c, r, glyphe, avantPlan, fond) {
    g.fillStyle = fond; g.fillRect(c * cw, r * HC, cw, HC);
    if (glyphe) { g.fillStyle = avantPlan; g.fillText(glyphe, c * cw + cw / 2, r * HC + HC / 2 + 1); }
  }
  function mesurer() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2), W = innerWidth, H = innerHeight;
    toile.width = Math.round(W * dpr); toile.height = Math.round(H * dpr);
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    g.font = POLICE; cw = Math.max(6, Math.ceil(g.measureText("M").width)); k = HC / cw;
    g.textAlign = "center"; g.textBaseline = "middle";
    cols = Math.ceil(W / cw); rows = Math.ceil(H / HC);
    haut = Math.ceil(($(".tete").getBoundingClientRect().bottom + scrollY) / HC);
    g.fillStyle = T.fond; g.fillRect(0, 0, W, H);
    for (let r = 0; r < rows; r += 2) for (let c = 0; c < cols; c += 4) peindre(c, r, ...fondCase(c, r));
    avant = new Map();
    for (const f of poissons) {
      const x = Math.min(Math.max(f.x, 2), cols - 2), y = Math.min(Math.max(f.y, (haut + 2) * k), (rows - 2) * k);
      f.trace = f.trace.map(([tx, ty]) => [tx + x - f.x, ty + y - f.y]);
      f.x = x; f.y = y;
    }
  }
  function nouveauPoisson(i) {
    const L = 13 + Math.random() * 7, a = (Math.random() < .5 ? 0 : Math.PI) + (Math.random() - .5) * .5;
    const x = 4 + Math.random() * Math.max(1, cols - 8), y = (haut + 2 + Math.random() * Math.max(1, rows - haut - 4)) * k;
    const f = {x, y, a, av: 0, v: 2.2 + Math.random() * 2, L, T: 1.5 + Math.random() * 0.9,
      phi: Math.random() * 6.3, couleur: i % 2 ? "orange" : "bleu", virage: null, trace: []};
    for (let s = .5; s <= L + 2; s += .5) f.trace.push([x - Math.cos(a) * s, y - Math.sin(a) * s]);
    return f;
  }
  function largeur(u) {
    if (u < .2) return .35 + u * 3.2;
    if (u < .5) return 1;
    if (u < .78) return 1 - (u - .5) * 2.9;
    return .2 + (u - .78) * 6;
  }
  function diriger(f, dt) {
    const H = rows * k, bas = H - 2 * k;
    if (!f.virage) {
      const gauche = f.x < 3 && Math.cos(f.a) < 0, droite = f.x > cols - 3 && Math.cos(f.a) > 0;
      if (gauche || droite || Math.random() < dt * .035) {
        const signe = (Math.cos(f.a) < 0) === (f.y > H / 2) ? 1 : -1;
        f.virage = {reste: Math.PI, signe};
      }
    }
    if (f.virage) {
      const pas = Math.min(f.virage.reste, 2.4 * dt);
      f.a += pas * f.virage.signe; f.virage.reste -= pas;
      if (f.virage.reste <= 1e-3) f.virage = null;
    } else {
      f.av = Math.max(-.8, Math.min(.8, (f.av + (Math.random() - .5) * 3 * dt) * Math.pow(.3, dt)));
      f.a += f.av * dt - Math.sin(2 * f.a) * .25 * dt;
    }
    const sens = Math.cos(f.a) >= 0 ? 1 : -1;
    if (f.y < (haut + 2) * k && Math.sin(f.a) < 0) f.a += sens * 1.6 * dt;
    if (f.y > bas && Math.sin(f.a) > 0) f.a -= sens * 1.6 * dt;
    f.a = Math.atan2(Math.sin(f.a), Math.cos(f.a));
    const v = f.v * (.85 + .15 * Math.sin(temps * 1.3 + f.phi));
    f.x += Math.cos(f.a) * v * dt; f.y = Math.max(f.y + Math.sin(f.a) * v * dt, (haut + 1.7) * k);
    const t0 = f.trace[0];
    if (Math.hypot(f.x - t0[0], f.y - t0[1]) >= .5) {
      f.trace.unshift([f.x, f.y]);
      if (f.trace.length > f.L * 2 + 4) f.trace.pop();
    }
  }
  function poser(cases, f) {
    const pts = [[f.x, f.y], ...f.trace];
    let seg = 0, d0 = 0, oeil = null;
    for (let s = 0; s <= f.L; s += .7) {
      while (seg < pts.length - 2 && d0 + Math.hypot(pts[seg + 1][0] - pts[seg][0], pts[seg + 1][1] - pts[seg][1]) < s) {
        d0 += Math.hypot(pts[seg + 1][0] - pts[seg][0], pts[seg + 1][1] - pts[seg][1]); seg++;
      }
      const A = pts[seg], B = pts[seg + 1], l = Math.hypot(B[0] - A[0], B[1] - A[1]) || 1e-6, q = Math.min(1, (s - d0) / l);
      const nx = (B[1] - A[1]) / l, ny = -(B[0] - A[0]) / l, u = s / f.L;
      const ond = Math.sin(f.phi + temps * 7 - s * .8) * .72 * u;
      const cx = A[0] + (B[0] - A[0]) * q + nx * ond, cy = A[1] + (B[1] - A[1]) * q + ny * ond;
      const w = largeur(u) * f.T, m = Math.max(1, Math.floor(w / .35)), base = 3 - u * 1.2;
      for (let i = 0; i <= m; i++) {
        const o = -w + i * 2 * w / m;
        const c = Math.floor(cx + nx * o), r = Math.floor((cy + ny * o) / k);
        if (c < 0 || r < haut || c >= cols || r >= rows) continue;
        const niveau = Math.max(0, Math.min(3, Math.round(base - Math.abs(o) * 2 / (w + .01))));
        const cle = r * cols + c, ancien = cases.get(cle);
        if (!ancien || ancien[0] < niveau) cases.set(cle, [niveau, f.couleur]);
      }
      if (oeil === null && u >= .12) {
        const cote = ny < 0 ? 1 : -1;
        oeil = [Math.floor(cx + nx * w * .45 * cote), Math.floor((cy + ny * w * .45 * cote) / k)];
      }
    }
    if (oeil && oeil[0] >= 0 && oeil[1] >= haut && oeil[0] < cols && oeil[1] < rows) cases.set(oeil[1] * cols + oeil[0], [4, f.couleur]);
  }
  function rendu(dt) {
    temps += dt;
    const cases = new Map(), etats = new Map(), H = rows * k;
    for (const f of poissons) diriger(f, dt);
    if (mode === "complets") {
      for (const f of poissons) if (Math.random() < dt * .3) bulles.push({x: f.x, y: f.y, v: 1.4 + Math.random() * 1.4, age: 0, ph: Math.random() * 6});
      if (Math.random() < dt * .7) bulles.push({x: Math.random() * cols, y: H - .5, v: 1.4 + Math.random() * 1.4, age: 0, ph: Math.random() * 6});
      bulles = bulles.filter(b => {
        b.age += dt; b.y -= b.v * k * dt; b.x += Math.sin(b.age * 3 + b.ph) * .6 * dt;
        const c = Math.floor(b.x), r = Math.floor(b.y / k);
        if (r < haut) return false;
        if (c >= 0 && c < cols && r < rows) {
          const gl = b.age < 1.2 ? "·" : b.age < 2.6 ? "°" : "o";
          etats.set(r * cols + c, [gl, gl === "·" ? T.bulle_douce : T.bulle, T.fond]);
        }
        return true;
      });
    }
    for (const f of poissons) poser(cases, f);
    for (const [cle, [niveau, couleur]] of cases) {
      const [fonds, devants] = teintes[couleur], c = cle % cols, r = (cle - c) / cols;
      const gl = niveau === 4 ? "o" : C.glyphes[(c * 7 + r * 13) % C.glyphes.length];
      etats.set(cle, [gl, devants[niveau], fonds[niveau]]);
    }
    for (const [cle, e] of etats) {
      const a = avant.get(cle);
      if (!a || a[0] !== e[0] || a[1] !== e[1] || a[2] !== e[2]) { const c = cle % cols; peindre(c, (cle - c) / cols, e[0], e[1], e[2]); }
    }
    for (const cle of avant.keys()) if (!etats.has(cle)) { const c = cle % cols, r = (cle - c) / cols; peindre(c, r, ...fondCase(c, r)); }
    avant = etats;
  }
  function image() {
    if (!actif) return;
    const maintenant = performance.now(), periode = 1000 / (mode === "complets" ? 15 : 8);
    const dt = Math.min(.2, (maintenant - dernier) / 1000);
    dernier = maintenant;
    rendu(dt);
    const cout = performance.now() - maintenant;
    if (cout > 40) {
      if (++lents >= 3 && mode === "complets") { lents = 0; appliquer("legers"); toast(t("effects_auto_light")); return; }
    } else lents = 0;
    ident = setTimeout(image, Math.max(1, periode - cout));
  }
  function demarrer() {
    if (actif || mode === "aucun" || document.hidden || !document.hasFocus()) return;
    actif = true; dernier = performance.now(); ident = setTimeout(image, 1000 / (mode === "complets" ? 15 : 8));
  }
  function arreter() { actif = false; clearTimeout(ident); }
  function appliquer(m) {
    arreter(); mode = m;
    document.body.classList.toggle("sans-effets", m === "aucun");
    activer($("#effets"), m);
    const n = m === "complets" ? 8 : m === "legers" ? 4 : 0;
    poissons = poissons.slice(0, n);
    while (poissons.length < n) poissons.push(nouveauPoisson(poissons.length));
    bulles = []; mesurer();
    if (n) { rendu(0); demarrer(); }
  }
  function redessiner() {
    mesurer();
    if (mode !== "aucun") rendu(0);
  }
  function colorer(theme) {
    T = C.themes[theme]; teintes = C.poissons[theme];
    redessiner();
  }
  addEventListener("blur", arreter);
  addEventListener("focus", demarrer);
  document.addEventListener("visibilitychange", () => document.hidden ? arreter() : demarrer());
  let minuteur = 0;
  addEventListener("resize", () => { clearTimeout(minuteur); minuteur = setTimeout(redessiner, 120); });
  return {appliquer, colorer, redessiner, mode: () => mode};
})();

const systemeSombre = matchMedia("(prefers-color-scheme: dark)");
let theme = "systeme";
function appliquerTheme(choix) {
  theme = document.documentElement.dataset.theme = choix;
  activer($("#themes"), choix);
  Aquarium.colorer(choix === "systeme" ? systemeSombre.matches ? "sombre" : "clair" : choix);
}
systemeSombre.addEventListener("change", () => appliquerTheme(theme));

$("#globe").appendChild(globe());
for (const l of C.langues) {
  const b = document.createElement("button");
  b.type = "button"; b.dataset.valeur = l; b.setAttribute("role", "menuitemradio"); b.lang = l;
  b.dir = C.rtl.includes(l) ? "rtl" : "ltr";
  const nom = document.createElement("span"), code = document.createElement("small");
  nom.textContent = C.noms[l]; code.textContent = l.toUpperCase();
  b.append(nom, code);
  b.addEventListener("click", () => choisirLangue(l, true));
  $("#menu-langue").appendChild(b);
}
menu($("#btn-langue"), $("#menu-langue"));
menu($("#btn-enregistrer"), $("#menu-enregistrer"));
for (const b of $("#menu-enregistrer").children) b.addEventListener("click", () => enregistrer(b.dataset.format));
for (const v of C.longueurs) $("#longueur").add(new Option(String(v), String(v)));
for (const s of C.separateurs) $("#separateur").add(new Option(s, s));
segments($("#types"), TYPES, v => { alphabet = v; reglageChange(); });
for (const p of C.presets) {
  const b = document.createElement("button");
  b.type = "button"; b.className = "preset";
  b.addEventListener("click", () => appliquerPreset(p));
  $("#presets").appendChild(b);
}
segments($("#themes"), THEMES, v => { try { localStorage.setItem("shintmikuji.theme", v); } catch (e) { } appliquerTheme(v); });
segments($("#effets"), EFFETS, v => { try { localStorage.setItem("shintmikuji.effets", v); } catch (e) { } Aquarium.appliquer(v); });
$("#nombre").max = $("#curseur").max = C.max;
for (const id of ["#prefixe", "#motif"]) $(id).addEventListener("input", reglageChange);
for (const id of ["#separateur", "#longueur", "#mots", "#opt-controle", "#debut"]) $(id).addEventListener("change", reglageChange);
$("#debut").addEventListener("input", reglageChange);
$("#debut").addEventListener("change", () => { $("#debut").value = lireDebut(); });
$("#nombre").addEventListener("input", () => { const n = lireNombre(); if (n) $("#curseur").value = n; });
$("#curseur").addEventListener("input", () => { $("#nombre").value = $("#curseur").value; });
for (const id of ["#prefixe", "#motif", "#nombre"]) $(id).addEventListener("keydown", e => { if (e.key === "Enter") $("#generer").click(); });
$("#generer").addEventListener("click", () => occuper($("#generer"), generer));
$("#codes").addEventListener("click", async e => {
  const b = e.target.closest("button"); if (!b) return;
  const i = +b.dataset.i;
  if (b.classList.contains("qr")) { ouvrirQr(i); return; }
  await copier(liste[i]);
  for (const x of document.querySelectorAll("#codes .copie")) x.classList.remove("copie");
  b.classList.add("copie"); toast(t("copied", {code: liste[i]}));
  montrerBillet(i);
});
$("#tout").addEventListener("click", async () => {
  if (!liste.length) { toast(t("nothing_copy"), true); return; }
  await copier(liste.join("\n")); toast(t("copied_all", {n: liste.length}));
});
$("#btn-options").addEventListener("click", () => basculer("options"));
$("#btn-details").addEventListener("click", () => basculer("details"));
$("#lien-motif").addEventListener("click", async () => {
  if (!personnalise) {
    let motif = "XXXX-XXXX";
    if (genre !== "memorable") try { motif = (await poster("api/exemple", reglages())).motif; } catch (e) { toast(e.message, true); return; }
    else genre = "simple";
    $("#motif").value = motif;
  }
  personnalise = !personnalise; reglageChange();
  if (personnalise) $("#motif").focus();
});
$("#verifier").addEventListener("input", verifier);
$("#opt-chaos").addEventListener("change", () => { try { localStorage.setItem("shintmikuji.chaos", $("#opt-chaos").checked ? "1" : "0"); } catch (e) { } chargerEtat(); });
$("#vider").addEventListener("click", async () => {
  if (!confirm(t("confirm_clear"))) return;
  try { await poster("api/vider", {}); toast(t("registry_cleared")); } catch (e) { toast(e.message, true); }
});
$("#qr-fermer").addEventListener("click", () => $("#fenetre-qr").close());
$("#fenetre-qr").addEventListener("click", e => { if (e.target === $("#fenetre-qr")) $("#fenetre-qr").close(); });
let choixLangue = null, choix = null, choixChaos = null, choixTheme = null;
try { choixLangue = localStorage.getItem("shintmikuji.langue"); choix = localStorage.getItem("shintmikuji.effets"); choixChaos = localStorage.getItem("shintmikuji.chaos"); choixTheme = localStorage.getItem("shintmikuji.theme"); } catch (e) { }
$("#opt-chaos").checked = !C.distant && (choixChaos === null ? C.chaos : choixChaos === "1");
$("#opt-chaos").disabled = $("#vider").hidden = C.distant;
const demande = new URLSearchParams(location.search).get("lang");
const navigateur = (navigator.languages || [navigator.language || "en"]).map(l => l.slice(0, 2).toLowerCase()).find(l => C.langues.includes(l));
lang = [demande, choixLangue, navigateur].find(l => C.langues.includes(l)) || "en";
appliquerPreset(C.presets[C.defaut]);
appliquerTheme(C.choix_theme.includes(choixTheme) ? choixTheme : "systeme");
const reduit = matchMedia("(prefers-reduced-motion: reduce)").matches;
if (C.effets === "aucun") for (const b of $("#effets").children) b.disabled = true;
Aquarium.appliquer(C.effets || (C.effets_valides.includes(choix) ? choix : reduit ? "aucun" : "complets"));
traduire();
if (reduit && !choix && C.effets !== "aucun") $("#note-effets").textContent = t("effects_reduced");
</script>
</body></html>
"""


def _textes_interface():
    exclus = ("cli_", "diag_", "launcher_", "reason_", "err_")
    return {lang: {k: v for k, v in table.items() if not k.startswith(exclus)} for lang, table in TEXTES.items()}


def _css_theme(theme, schema):
    return f"{{color-scheme:{schema};" + "".join(
        f"--{k.replace('_', '-')}:{v};" for k, v in THEMES[theme].items()) + "}"


def page_web(effets=None, chaos=False, distant=False):
    clair, sombre = _css_theme("clair", "light"), _css_theme("sombre", "dark")
    css = (f":root{clair}@media (prefers-color-scheme:dark){{:root:not([data-theme=clair]){sombre}}}"
           f":root[data-theme=sombre]{sombre}")
    config = {"themes": THEMES, "choix_theme": CHOIX_THEME, "presets": PRESETS, "defaut": PRESET_DEFAUT, "max": MAX_CODES_INTERFACE,
              "effets": effets, "effets_valides": list(EFFETS), "poissons": POISSONS, "glyphes": GLYPHES_POISSON,
              "textes": _textes_interface(), "langues": list(LANGUES), "noms": NOMS_LANGUES, "rtl": list(LANGUES_RTL),
              "separateurs": list(SEPARATEURS), "longueurs": list(LONGUEURS), "chaos": bool(chaos) and not distant,
              "distant": bool(distant)}
    donnees = json.dumps(config, ensure_ascii=False).replace("</", "<\\/")
    return PAGE_WEB.replace("/*THEME*/", css).replace("/*CONFIG*/null", donnees).encode("utf-8")


HOTE_LOCAL = "127.0.0.1"
CONNEXIONS_MUETTES = 64


def _est_ip(hote):
    for famille_ip in (socket.AF_INET, socket.AF_INET6):
        try:
            socket.inet_pton(famille_ip, hote)
            return True
        except (OSError, ValueError):
            pass
    return False


def _hote_local(hote):
    return hote in ("localhost", "::1") or hote.startswith("127.") and _est_ip(hote)


class EtatWeb:

    def __init__(self, chaos_permis=True):
        self.chaos_permis = chaos_permis
        self.verrou = threading.Lock()
        self.en_cours = False
        self.resume = {"pret": False}

    def recolter(self):
        if not self.chaos_permis:
            return
        with self.verrou:
            if self.en_cours:
                return
            self.en_cours = True
        if "sources" not in self.resume:
            self.resume = {"pret": False}
        threading.Thread(target=self._travail, daemon=True).start()

    def _travail(self):
        try:
            from . import chaos
            graine, resultats = chaos.recolter()
            chaos.ensemencer(graine)
            par_cle = {s[0]: s for s in chaos.sources_du_systeme()}
            ordre = chaos.CATEGORIES.index
            self.resume = {
                "pret": True,
                "systeme": {"windows": "Windows", "linux": "Linux", "autre": sys.platform}[chaos.famille()],
                "ok": sum(1 for r in resultats.values() if r[0] == "ok"),
                "total": len(resultats),
                "octets": len(graine),
                "sources": [[c, par_cle[c][1], r[0], r[2]]
                            for c, r in sorted(resultats.items(), key=lambda e: ordre(par_cle[e[0]][1]))],
            }
        except Exception:
            self.resume = {"pret": True, "echec": True}
        finally:
            self.en_cours = False


def _options_demande(demande, lang):
    motif = demande.get("motif")
    memorable = bool(demande.get("memorable"))
    if memorable and motif == "":
        motif = None
    if not memorable and "prefixe" in demande:
        prefixe, sep, longueur = demande.get("prefixe"), demande.get("sep", "-"), demande.get("longueur", 5)
        if not isinstance(prefixe, str) or not isinstance(sep, str) or longueur not in LONGUEURS:
            raise TypeError(texte("err_motif_type", lang))
        motif = motif_simple(prefixe[:40], sep[:3], longueur, lang)
    return dict(motif=motif, alphabet=demande.get("alphabet", "alnum"), check=bool(demande.get("check")),
                start=demande.get("start", 1), memorable=memorable, words=demande.get("words", 2),
                sep=demande.get("sep", "-"), lang=lang)


def _gestionnaire(page, etat, jeton=None):
    from http.server import BaseHTTPRequestHandler
    from urllib.parse import parse_qs

    prefixe = "/" + jeton if jeton else ""

    class Gestionnaire(BaseHTTPRequestHandler):
        server_version = "ShintMikuji"
        sys_version = ""
        timeout = 10
        lang = "en"

        def parse_request(self):
            complete = super().parse_request()
            self.server.ecoutee(self.connection)
            self.connection.settimeout(60)
            return complete

        def log_message(self, *_args):
            pass

        def _envoyer(self, statut, corps, type_contenu="application/json; charset=utf-8", nom=None):
            if not isinstance(corps, bytes):
                corps = json.dumps(corps, ensure_ascii=False).encode("utf-8")
            self.send_response(statut)
            self.send_header("Content-Type", type_contenu)
            self.send_header("Content-Length", str(len(corps)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            if nom:
                self.send_header("Content-Disposition", f'attachment; filename="{nom}"')
            self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'unsafe-inline'; "
                             "style-src 'unsafe-inline'; connect-src 'self'; img-src 'self' blob:; "
                             "base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(corps)

        def _erreur(self, statut, cle, **valeurs):
            self._envoyer(statut, {"erreur": texte(cle, self.lang, **valeurs)})

        def _chemin(self):
            hote = (self.headers.get("Host") or "").strip().lower()
            hote = hote[1:hote.find("]")] if hote.startswith("[") else hote.rsplit(":", 1)[0]
            if not (_hote_local(hote) if not jeton else (hote == "localhost" or _est_ip(hote))):
                self._erreur(421, "web_bad_host")
                return None
            chemin, _, requete = self.path.partition("?")
            if jeton:
                if chemin == prefixe:
                    self.send_response(301)
                    self.send_header("Location", prefixe + "/")
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return None
                debut = chemin[:len(prefixe) + 1]
                if not hmac.compare_digest(debut.encode(), (prefixe + "/").encode()):
                    self._erreur(403, "web_token_required")
                    return None
                chemin = chemin[len(prefixe):]
            return chemin, requete

        def do_GET(self):
            demande = self._chemin()
            if demande is None:
                return
            chemin, requete = demande
            if chemin in ("/", "/index.html"):
                self._envoyer(200, page, "text/html; charset=utf-8")
            elif chemin == "/api/etat":
                lang = parse_qs(requete).get("lang", ["en"])[0]
                resume = dict(etat.resume, chaos_permis=etat.chaos_permis)
                if "sources" in resume:
                    resume["sources"] = [[*s[:3], traduire_detail(s[3], lang)[:120]] for s in resume["sources"]]
                self._envoyer(200, resume)
            elif chemin == "/api/qr":
                valeurs = parse_qs(requete)
                try:
                    self._envoyer(200, qr_png(valeurs.get("code", [""])[0], echelle=10,
                                              lang=valeurs.get("lang", ["en"])[0]), "image/png")
                except ValueError as e:
                    self._envoyer(400, {"erreur": str(e)})
            elif chemin == "/favicon.ico":
                self._envoyer(204, b"", "image/x-icon")
            else:
                self._erreur(404, "web_not_found")

        do_HEAD = do_GET

        def _lire_json(self, limite):
            if not (self.headers.get("Content-Type") or "").startswith("application/json"):
                self._erreur(415, "web_json_type")
                return None
            try:
                taille = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                taille = -1
            if not 0 < taille <= limite:
                self._erreur(413, "web_too_big")
                return None
            corps, self.a_lire = self.rfile.read(taille), 0
            try:
                demande = json.loads(corps.decode("utf-8"))
                json.dumps(demande, ensure_ascii=False).encode("utf-8")
                if not isinstance(demande, dict):
                    raise ValueError
            except (ValueError, RecursionError):
                self._erreur(400, "web_bad_json")
                return None
            if demande.get("lang") in LANGUES:
                self.lang = demande["lang"]
            return demande

        def _finir_lecture(self):
            self.connection.settimeout(2)
            try:
                while self.a_lire > 0:
                    lu = len(self.rfile.read(min(65536, self.a_lire)))
                    self.a_lire = self.a_lire - lu if lu else 0
            except OSError:
                pass

        def do_POST(self):
            taille = self.headers.get("Content-Length") or ""
            self.a_lire = min(int(taille), 8 << 20) if taille.isdecimal() else 0
            try:
                self._traiter_post()
            finally:
                self._finir_lecture()

        def _traiter_post(self):
            demande = self._chemin()
            if demande is None:
                return
            origine = self.headers.get("Origin")
            if origine is not None and origine.lower() != "http://" + self.headers["Host"].strip().lower():
                return self._erreur(403, "web_bad_host")
            chemin = demande[0]
            actions = {"/api/codes": self._codes, "/api/exemple": self._exemple, "/api/verifier": self._verifier,
                       "/api/vider": self._vider, "/api/zip": self._zip, "/api/csv": self._csv,
                       "/api/xlsx": self._xlsx, "/api/recolter": self._recolter}
            if chemin not in actions:
                return self._erreur(404, "web_not_found")
            demande = self._lire_json(1 << 20 if chemin in ("/api/zip", "/api/csv", "/api/xlsx") else 4096)
            if demande is not None:
                try:
                    actions[chemin](demande)
                except (TypeError, ValueError) as e:
                    self._envoyer(400, {"erreur": str(e)})

        def _codes(self, demande):
            n = demande.get("n", 1)
            if isinstance(n, int) and not isinstance(n, bool) and n > MAX_CODES_INTERFACE:
                return self._erreur(400, "web_max", max=MAX_CODES_INTERFACE)
            chaos = bool(demande.get("chaos")) and etat.chaos_permis
            options = _options_demande(demande, self.lang)
            options.update(safe=demande.get("safe", True) is not False,
                           registry=True if demande.get("unique") else None, mode="chaos" if chaos else "secure")
            liste = codes(options.pop("motif"), n, **options)
            self._envoyer(200, {"codes": liste})
            if chaos:
                etat.recolter()

        def _exemple(self, demande):
            options = _options_demande(demande, self.lang)
            motif = options.pop("motif")
            self._envoyer(200, {"exemple": exemple(motif, **options), "motif": motif})

        def _verifier(self, demande):
            prefixe = demande.get("prefixe")
            valide = verify(demande.get("code"), demande.get("alphabet", "alnum"),
                            memorable=bool(demande.get("memorable")), prefix=prefixe if isinstance(prefixe, str) else "")
            self._envoyer(200, {"valide": valide})

        def _recolter(self, demande):
            if demande.get("chaos") is True and "sources" not in etat.resume:
                etat.recolter()
            self._envoyer(200, {"ok": True})

        def _vider(self, _demande):
            if jeton:
                return self._erreur(403, "web_remote_clear")
            vider_registre(lang=self.lang)
            self._envoyer(200, {"ok": True})

        def _liste(self, demande):
            liste = demande.get("codes")
            if not isinstance(liste, list) or not all(isinstance(c, str) for c in liste):
                raise TypeError(texte("web_bad_json", self.lang))
            return liste[:MAX_CODES_INTERFACE]

        def _zip(self, demande):
            self._envoyer(200, qr_zip(self._liste(demande), lang=self.lang), "application/zip", "qr-codes.zip")

        def _csv(self, demande):
            donnees = ("\ufeff" + csv_texte(self._liste(demande), self.lang)).encode("utf-8")
            self._envoyer(200, donnees, "text/csv; charset=utf-8", "codes.csv")

        def _xlsx(self, demande):
            self._envoyer(200, xlsx_octets(self._liste(demande), self.lang),
                          "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "codes.xlsx")

    return Gestionnaire


def _ecran_disponible():
    return sys.platform in ("win32", "darwin") or bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))


def servir_web(hote=HOTE_LOCAL, port=None, navigateur=True, effets=None, sortie=None, lang=None,
               autoriser_distant=False, chaos=False):
    """Serve the ShintMikuji page on http://127.0.0.1 (another address only with autoriser_distant=True)."""
    import socketserver
    from http.server import ThreadingHTTPServer
    sortie = sortie or sys.stdout
    distant = hote != HOTE_LOCAL
    if distant and not autoriser_distant:
        raise ValueError(texte("web_remote_refused", lang, host=hote))
    jeton = secrets.token_urlsafe(24) if distant else None

    class Serveur(ThreadingHTTPServer):
        daemon_threads = True
        allow_reuse_address = sys.platform != "win32"
        request_queue_size = 128
        address_family = socket.AF_INET6 if ":" in hote else socket.AF_INET

        def __init__(self, *args):
            self.verrou, self.muettes = threading.Lock(), {}
            super().__init__(*args)

        def process_request(self, connexion, adresse):
            with self.verrou:
                if len(self.muettes) >= CONNEXIONS_MUETTES:
                    with contextlib.suppress(OSError):
                        next(iter(self.muettes)).shutdown(socket.SHUT_RDWR)
                    del self.muettes[next(iter(self.muettes))]
                self.muettes[connexion] = True
            super().process_request(connexion, adresse)

        def ecoutee(self, connexion):
            with self.verrou:
                self.muettes.pop(connexion, None)

        def shutdown_request(self, connexion):
            self.ecoutee(connexion)
            super().shutdown_request(connexion)

        def server_bind(self):
            if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
                self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            socketserver.TCPServer.server_bind(self)
            self.server_name, self.server_port = "shintmikuji", self.server_address[1]

    etat = EtatWeb(chaos_permis=not distant)
    gestionnaire = _gestionnaire(page_web(effets, chaos, distant), etat, jeton)
    serveur, erreur = None, None
    for essai in ([port] if port is not None else [8765, 0]):
        try:
            serveur = Serveur((hote, essai), gestionnaire)
            break
        except OSError as e:
            erreur = e
    if serveur is None:
        raise ValueError(texte("web_listen", lang, host=hote, port=port, error=erreur.strerror or erreur))
    try:
        reprendre_ancien_registre(lang)
    except ValueError as e:
        print(e, file=sys.stderr, flush=True)
    if chaos and not distant:
        etat.recolter()
    port_reel = serveur.server_address[1]
    if hote in ("", "0.0.0.0", "::"):
        from .sensors_common import _ip_locale
        affiche = _ip_locale() or HOTE_LOCAL
    else:
        affiche = f"[{hote}]" if ":" in hote else hote
    url = f"http://{affiche}:{port_reel}/" + (jeton + "/" if jeton else "")
    if distant:
        print(texte("web_warning", lang, host=hote), file=sys.stderr, flush=True)
    print(texte("web_url", lang, url=url), file=sortie)
    ouvert = False
    if navigateur and _ecran_disponible():
        import webbrowser
        try:
            ouvert = webbrowser.open(url)
        except Exception:
            ouvert = False
    print(texte("web_opened" if ouvert else "web_copy", lang), texte("web_stop", lang), file=sortie, flush=True)
    try:
        serveur.serve_forever(poll_interval=0.3)
    except KeyboardInterrupt:
        print("\n" + texte("web_stopped", lang), file=sortie)
    finally:
        serveur.server_close()
    return 0
