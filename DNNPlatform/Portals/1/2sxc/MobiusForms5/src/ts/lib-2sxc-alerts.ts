/*
  This is a shared code used in various 2sxc apps. Make sure that they are in sync, so if you improve it, improve all 2sxc apps which use this. 
  ATM they are:
  - EventsAndCourses6
  - MobiusForms5
  The master with the newest / best version must always be the Gallery7, the others should then get a fresh copy.
  Because this is shared, all parameters like DOM-IDs etc. must be provided in the Init-call that it can work across apps
*/ 

// .alert class needs to be included in alert message
export function showAlert(wrapper: Element, responseMessageElement: string) {
  wrapper.querySelectorAll('.alert').forEach((elem: HTMLElement) => elem.style.display = 'none');
  if (responseMessageElement !== '') {
    // W2-84 (#2642): the template may not carry this alert element — show nothing instead of throwing
    const message = wrapper.querySelector(`#${responseMessageElement}`) as HTMLElement;
    if (message) message.style.display = 'block';
  }
}

export function showConfigWarnings(wrapper: Element, attribute: string) {
  wrapper.querySelectorAll(`[${attribute}]`)
    .forEach((elem: HTMLElement) => elem.style.display = 'block');
}
