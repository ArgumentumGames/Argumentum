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

    let sending: Promise<any>
    try {
      sending = sendForm(formValues, submitButtom, endpoint)
    } catch (error) {
      sending = Promise.reject(error)
    }

    sending.then(
      (result: any) => {
        // error response: the visitor may retry, so the button comes back
        if(!result.ok) {
          if(debug) console.log('error', result.status);

          showAlert(mobiusWrapper, 'msgError')
          showConfigWarnings(mobiusWrapper, 'app-mobius5-config-warning')
          enableInputs(mobiusWrapper)
          submitButtom.removeAttribute('disabled')

          addTrackingEvent('trackMobiusForm', 'mobius-form', submitButtom.innerText)
          return
        }

        // success: the button stays disabled — a second click would save the form twice
        if(debug) console.log('success', result.json())
        submitButtom.setAttribute("disabled", "")

        showAlert(mobiusWrapper, 'msgOk')
        showConfigWarnings(mobiusWrapper, 'app-mobius5-config-warning')
        disableInputs(mobiusWrapper, false)

        addTrackingEvent('trackMobiusForm', 'mobius-form', submitButtom.innerText)
      },
      (error: any) => {
        // no response at all (network failure, $2sxc error): same exit as an error response
        if(debug) console.log('send failed', error);

        showAlert(mobiusWrapper, 'msgError')
        showConfigWarnings(mobiusWrapper, 'app-mobius5-config-warning')
        enableInputs(mobiusWrapper)
        submitButtom.removeAttribute('disabled')

        addTrackingEvent('trackMobiusForm', 'mobius-form', submitButtom.innerText)
      })

    //#endregion
  })
}