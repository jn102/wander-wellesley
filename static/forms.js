

async function submitForm(url, form) {
    const formData = new FormData(form);
    console.log('sending data', formData);
    const response = await fetch(url,
                                 {method: "POST",
                                  body: formData});
    const data = await response.json();
    // assume that data.error is either False or an error string
    if( data.error ) {
        alert("ERROR: "+data.error)
    }
    console.log('got response', data)
}

function formSubmissionButton(buttonSelector, formSelector, url) {
    const button = document.querySelector(buttonSelector)
    if(!button) {
        alert('ERROR: could not find button: '+buttonSelector)
    }
    const form = document.querySelector(formSelector)
    if(!form) {
        alert('ERROR: could not find form: '+formSelector)
    }

    console.log('button')
    button.addEventListener('click', function () { submitForm(url, form); });
}
