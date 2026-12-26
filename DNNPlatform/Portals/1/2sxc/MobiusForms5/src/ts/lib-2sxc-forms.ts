let Pristine = require('../../node_modules/pristinejs')
declare let $2sxc: any

/*
  This is a shared code used in various 2sxc apps. Make sure that they are in sync, so if you improve it, improve all 2sxc apps which use this. 
  ATM they are:
  - EventsAndCourses6
  - MobiusForms5
  The master with the newest / best version must always be the Gallery7, the others should then get a fresh copy.
  Because this is shared, all parameters like DOM-IDs etc. must be provided in the Init-call that it can work across apps
*/

const promiseFileMap = (file: { Encoded: Promise<unknown>}) => {
  if (!file.Encoded) return file
  // W2-84 (#2642): a failed file read must reject — without it the promise never settles
  return new Promise((resolve, reject) => {
    file.Encoded.then((result) => resolve({...file, Encoded: result}), (error) => reject(error))
  })
};

// automatically build the send-object with all properties, 
// based on all form-fields which have a item-property=""
export async function getFormValues(formWrapper: Element): Promise<any> {
  let data: any = {
    Files: []
  };

  const fields = formWrapper.querySelectorAll('input,textarea,select');
  fields.forEach((formField: HTMLInputElement) => {
    const fieldKey = getFieldKey(formField)
    if (!fieldKey || !formField.value) return
    if (formField.getAttribute('type') && formField.getAttribute('type').toLowerCase() == 'file') {
      data['Files'].push(
        {
          ...getFieldValue(formField) as object,
          Field: fieldKey
        }
      )
      return
    }
    data[fieldKey] = getFieldValue(formField)
  })

  return Promise.all(data.Files.map(promiseFileMap)).then(loadedFiles => {
    return { ...data, Files: loadedFiles }
  })
}

function getFieldKey(formField: HTMLInputElement): string {
  // get the property name from special-attribut, name OR id
  return formField.getAttribute('name') || formField.getAttribute('id');
}

function getFieldValue(formField: HTMLInputElement): { Encoded: Promise<unknown>, Name: string } | unknown {
  // extract data from file fields
  if (!formField.getAttribute('type')) return formField.value
  switch (formField.getAttribute('type').toLowerCase()) {
    case 'file':
      const file = formField.files[0];
      if (!file) return;
      return {
        Name: file.name,
        // W2-84 (#2642): a read that errors or is aborted rejects; before, only onload was wired and
        // the promise never settled — the form stayed blocked, button disabled, no message
        Encoded: new Promise((resolve, reject) => {
          const reader = new FileReader();
          reader.onload = (e) => { resolve(e.target.result) };
          reader.onerror = () => { reject(reader.error || new Error('file read failed')) };
          reader.onabort = () => { reject(reader.error || new Error('file read aborted')) };
          reader.readAsDataURL(file);
        })
      }
    case 'radio': return formField.value
    case 'checkbox': return formField.checked ? "True" : "False"
    default: return formField.value
  }
}

export function validateForm(formWrapper: Element): boolean {
  const pristine = new Pristine(formWrapper);
  return pristine.validate();
}

export function sendForm(formData: any, submitButtom: HTMLButtonElement, endpoint: string = "Form/ProcessForm"): Promise<unknown> {
  const sxc = $2sxc(submitButtom);
  // W2-105 (#2642): in the served 2sxc 22.01, `webApi.fetch` is deprecated and reads the body as JSON
  // (`fetchJson`); a 204 has no body, the read rejects, and the page shows "error" after an accepted
  // send. `fetchRaw` returns the response itself, whose `.ok` the caller reads.
  return sxc.webApi.fetchRaw(endpoint, formData)
}

export function disableInputs(wrapper: Element, state: boolean) {
  wrapper.classList.toggle('disable', state)
  wrapper.querySelectorAll('input,textarea,select').forEach((elem: HTMLElement) => elem.setAttribute('disabled', 'true'));
}

export function enableInputs(wrapper: Element) {
  wrapper.classList.remove('disable')
  // W2-84 (#2642): setAttribute('disabled', 'false') left the boolean attribute present, so the field
  // stayed disabled (measured in Chromium, W2-81); the attribute itself has to go
  wrapper.querySelectorAll('input,textarea,select').forEach((elem: HTMLElement) => elem.removeAttribute('disabled'));
}