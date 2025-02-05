let clicked;

function getObjs(url){
    fetch(url)
    .then(response => response.json())
    .then(data => {
        console.log(data);
        let contentDisplay = document.querySelector('.content-display');
        contentDisplay.innerHTML = '';
        data.objectsToDisplay.forEach(obj => {
            let card = document.createElement('div');
            card.className = 'card';
            card.onclick = () => location.href = `detail/${obj.uniqueID}`;
            card.innerHTML = `
            <img src="/media/${obj.thumbnail}" alt="Avatar" style="width:100%; min-width: 200px; max-width: 300px;">
            <div class="container">
                <h4><b>${obj.title}</b></h4>
                <p>${obj.author}</p>
            </div>
            `;
            contentDisplay.appendChild(card);
        });
    })
    .catch(error => console.error('Error fetching data:', error));
}


function showSubcategories(event) {
    let categoryButtons = document.querySelectorAll('.category-btn');

    categoryButtons.forEach(btn => {
        btn.style.backgroundColor = '#FFBF00';
        btn.style.color = 'white';
    });
    console.log(categoryButtons)
    if (clicked !== event.target || !clicked) {
        console.log(event.target);
        console.log(clicked)
        clicked = event.target;
        clicked.style.backgroundColor = '#326872';
        document.getElementById('subcategory-section').style.display = 'block';
        let url = `/library/${clicked.innerText}`;
        getObjs(url);
    } else {            
        document.getElementById('subcategory-section').style.display = 'none';
        clicked = null;
        let url = `/library/all`;
        getObjs(url);

    }
}

document.addEventListener('DOMContentLoaded', function() {
    document.getElementById('era').onchange = function() {
        let era = document.getElementById('era').value;
        let region = document.getElementById('region').value;
        let style = document.getElementById('style').value;

        let url = `/library/${clicked.innerText}-${era}-${region}-${style}`;
        getObjs(url);
    }
    document.getElementById('region').onchange = function() {
        let era = document.getElementById('era').value;
        let region = document.getElementById('region').value;
        let style = document.getElementById('style').value;

        let url = `/library/${clicked.innerText}-${era}-${region}-${style}`;
        getObjs(url);
    }
    document.getElementById('style').onchange = function() {
        let era = document.getElementById('era').value;
        let region = document.getElementById('region').value;
        let style = document.getElementById('style').value;

        let url = `/library/${clicked.innerText}-${era}-${region}-${style}`;
        getObjs(url);
    }

    function openChatbot() {
        alert('Chatbot opened! Ask your questions.');
    }
});