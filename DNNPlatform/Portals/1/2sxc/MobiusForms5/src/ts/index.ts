import { showAlert, showConfigWarnings } from './lib-2sxc-alerts';
import { disableInputs, enableInputs, getFormValues, sendForm, validateForm } from './lib-2sxc-forms';
import { getRecaptchaToken, requiresRecaptcha } from './lib-2sxc-recaptcha';
import { addTrackingEvent } from './lib-2sxc-tracking';

const debug = true;

var winAny = window as any;
winAny.appMobius5 ??= {};
winAny.appMobius5.init ??= initAppMobius5;

function initAppMobius5({ domAttribute } : { domAttribute: string }) {
  if (document.getElementsByTagName('form').length) document.getElementsByTagName('form')[0].setAttribute('novalidate', '');
  if (debug) console.log("Mobius5 loading, debug is enabled");

  const mobiusWrapper = document.querySelectorAll(`[${domAttribute}]`)[0];

  if(!mobiusWrapper) return

  const submitButtom = (mobiusWrapper.querySelectorAll('[app-mobius5-send]')[0] as HTMLButtonElement)
  submitButtom.addEventListener('click', async (event: Event) => {
    event.preventDefault();

    // one send at a time: while disabled, a click cannot start a second request
    if (submitButtom.disabled) return
    submitButtom.setAttribute('disabled', '')

    try {
      await submitMobius5(event, mobiusWrapper, submitButtom)
    } catch (error) {
      // W2-84 (#2642): any unexpected error gives the button and the fields back FIRST, then a guarded
      // alert — nothing can leave the visitor with a disabled form and no way to retry
      if (debug) console.log('submit failed', error);
      submitButtom.removeAttribute('disabled')
      enableInputs(mobiusWrapper)
      showAlert(mobiusWrapper, 'msgError')
    }
  })
}

async function submitMobius5(event: Event, mobiusWrapper: Element, submitButtom: HTMLButtonElement) {
  const eventBtn = event.currentTarget as HTMLElement;
  addTrackingEvent('trackMobiusForm', 'mobius-form', eventBtn.innerText)

  var valid = validateForm(mobiusWrapper)
  if (!valid) {
    submitButtom.removeAttribute('disabled')
    showAlert(mobiusWrapper, 'msgIncomplete')
    return
  }

  const formValues = await getFormValues(mobiusWrapper)
  console.log(formValues)

  if (requiresRecaptcha(mobiusWrapper)) {
    let token: any = null
    try {
      token = await getRecaptchaToken(mobiusWrapper)
    } catch (error) {
      if(debug) console.log('recaptcha error', error);
    }
    if (!token) {
      submitButtom.removeAttribute('disabled')
      return showAlert(mobiusWrapper, 'msgRecap')
    }

    // set token for backend
    formValues.Recaptcha = token
  }

  const mailchimp = mobiusWrapper.classList.contains('app-mobius5-mailchimp');
  formValues.MailChimp = mailchimp;

  // imply that message is sending by ui modifications

  disableInputs(mobiusWrapper, true)
  showAlert(mobiusWrapper, 'msgSending')

  //#region request handling

  let endpoint = (mobiusWrapper as HTMLElement).dataset.webservice // (should be "Form/ProcessForm" or a custom override)

  // W2-84 (#2642): a synchronous throw from sendForm propagates to the caller's try/catch —
  // the same exit as a rejected request, so no inner try/catch is needed here any more
  return sendForm(formValues, submitButtom, endpoint).then(
    (result: any) => {
      // error response: the visitor may retry, so the button and the fields come back first
      if(!result.ok) {
        if(debug) console.log('error', result.status);

        enableInputs(mobiusWrapper)
        submitButtom.removeAttribute('disabled')
        showAlert(mobiusWrapper, 'msgError')
        showConfigWarnings(mobiusWrapper, 'app-mobius5-config-warning')

        addTrackingEvent('trackMobiusForm', 'mobius-form', submitButtom.innerText)
        return
      }

      // success: the button stays disabled — a second click would save the form twice.
      // W2-84 (#2642): an error while dressing up a recorded success is logged and swallowed, it never
      // gives the button back
      submitButtom.setAttribute("disabled", "")
      try {
        showAlert(mobiusWrapper, 'msgOk')
        // P24-197 (#2642): `result.json()` returns a PROMISE — on the accepted 204 (no body)
        // it REJECTS, it does not throw: this try/catch never saw it, and every accepted
        // send left an unhandled rejection in the visitor's console. The status carries the
        // same information, reads no body and creates no promise nobody waits for.
        if(debug) console.log('success', result.status)
        showConfigWarnings(mobiusWrapper, 'app-mobius5-config-warning')
        disableInputs(mobiusWrapper, false)

        addTrackingEvent('trackMobiusForm', 'mobius-form', submitButtom.innerText)
      } catch (error) {
        if (debug) console.log('success handler failed', error);
      }
    },
    (error: any) => {
      // no response at all (network failure, $2sxc error): same exit as an error response
      if(debug) console.log('send failed', error);

      enableInputs(mobiusWrapper)
      submitButtom.removeAttribute('disabled')
      showAlert(mobiusWrapper, 'msgError')
      showConfigWarnings(mobiusWrapper, 'app-mobius5-config-warning')

      addTrackingEvent('trackMobiusForm', 'mobius-form', submitButtom.innerText)
    })

  //#endregion
}
