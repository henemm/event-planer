// „Link erneut schicken“: Wer ein Event angelegt und eine E-Mail-Adresse hinterlegt hat, bekommt die Links per Mail.
// Die Antwort des Dienstes ist immer dieselbe; die Seite verrät deshalb nie, ob die Adresse bekannt ist.
import { $, api, t, te, texteLaden, sprache, datenschutzLink } from './seite.js';

function formular(wert = '') {
  $('#inhalt').innerHTML = `
    <h1>${te('link.titel')}</h1>
    <p class="hint">${te('link.text')}</p>
    <form id="form" class="stapel" novalidate>
      <div class="fld"><label for="email">${te('link.feld')}</label>
        <input class="in" id="email" type="email" autocomplete="email" inputmode="email" required></div>
      <p class="blatt-fehler" id="fehler" role="alert" hidden></p>
      <div class="foot"><button class="btn" id="senden">${te('link.knopf')}</button></div>
    </form>
    <p class="hint">${te('link.hinweis')}</p>`;
  $('#email').value = wert;
  $('#form').addEventListener('submit', async ereignis => {
    ereignis.preventDefault();
    const email = $('#email').value.trim(), fehler = $('#fehler');
    fehler.hidden = true;
    $('#senden').disabled = true;
    try {
      await api('POST', '/api/link', { email, sprache });
      fertig(email);
    } catch (f) {
      fehler.textContent = f.message;
      fehler.hidden = false;
      $('#senden').disabled = false;
    }
  });
}

function fertig(email) {
  $('#inhalt').innerHTML = `
    <h1>${te('link.fertig.titel')}</h1>
    <p>${te('link.fertig.text')}</p>
    <div class="foot"><button class="btn quiet" id="nochmal">${te('link.fertig.nochmal')}</button></div>`;
  $('#nochmal').addEventListener('click', () => formular(email));
}

await texteLaden();
$('#name').textContent = t('name');
formular();
datenschutzLink();
