// Global Application State
let state = {
    characters: [],
    selectedCharacterId: null,
    carouselIndex: 0,
    carouselInterval: null
};

// Combat class description registry
const classDetails = {
    "Defense": {
        icon: "🛡️",
        name: "Defensa (Defense)",
        desc: "Protegen la línea delantera absorbiendo daño y aplicando escudos para proteger al equipo (ej. Hollyberry Cookie, Strawberry Cookie)."
    },
    "Charge": {
        icon: "⚔️",
        name: "Carga (Charge)",
        desc: "Luchadores de primera línea que atacan cuerpo a cuerpo, rompen las filas enemigas y aplican desventajas (ej. Dark Cacao Cookie, GingerBrave, Pitaya Dragon Cookie)."
    },
    "Magic": {
        icon: "🔮",
        name: "Magia (Magic)",
        desc: "Lanzan hechizos de alto impacto desde la línea media, infligiendo gran daño en área y control de masas (ej. Espresso Cookie, Wizard Cookie, Moonlight Cookie, Shadow Milk Cookie)."
    },
    "Ambush": {
        icon: "👣",
        name: "Emboscada (Ambush)",
        desc: "Saltan a la línea trasera del enemigo para eliminar rápidamente a los oponentes más débiles o curadores (ej. Chili Pepper Cookie, Black Pearl Cookie)."
    },
    "Bomber": {
        icon: "💣",
        name: "Bombardero (Bomber)",
        desc: "Arrojan proyectiles explosivos que causan daño en área masivo y aplican efectos de estado negativos como veneno o quemaduras (ej. Sea Fairy Cookie)."
    },
    "Ranged": {
        icon: "🎯",
        name: "Tirador (Ranged)",
        desc: "Atacantes a distancia constante que disparan proyectiles rápidos desde la línea trasera (ej. Rye Cookie, Golden Cheese Cookie)."
    },
    "Support": {
        icon: "🤝",
        name: "Apoyo (Support)",
        desc: "Ofrecen mejoras de estadísticas, escudos de protección, reducción de tiempos de espera o curación secundaria al equipo (ej. Cotton Cookie, White Lily Cookie, Eternal Sugar Cookie)."
    },
    "Healer": {
        icon: "💚",
        name: "Curación (Healer)",
        desc: "Se concentran principalmente en restaurar la salud de todo el equipo de forma directa y purificar efectos nocivos (ej. Pure Vanilla Cookie, Mystic Flour Cookie)."
    }
};

// ==========================================================================
// SECURITY & SANITIZATION
// ==========================================================================
function escapeHTML(str) {
    if (!str) return '';
    return str.replace(/[&<>'"]/g, 
        tag => ({
            '&': '&amp;',
            '<': '&lt;',
            '>': '&gt;',
            "'": '&#39;',
            '"': '&quot;'
        }[tag] || tag)
    );
}

// ==========================================================================
// AUTHENTICATION LOGIC
// ==========================================================================
async function checkAuthStatus() {
    try {
        const res = await fetch('/api/status');
        const data = await res.json();
        
        if (data.authenticated) {
            showApp();
        } else {
            showLogin();
        }
    } catch (err) {
        showLogin();
    }
}

function showLogin() {
    document.getElementById('login-screen').classList.remove('hidden');
    document.getElementById('app-container').classList.add('hidden');
    stopCarousel();
}

function showApp() {
    document.getElementById('login-screen').classList.add('hidden');
    document.getElementById('app-container').classList.remove('hidden');
    initApp();
}

// Login Submit
document.getElementById('login-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const email = document.getElementById('email-input').value.trim();
    const password = document.getElementById('password-input').value;
    const errorMsgDiv = document.getElementById('login-error');
    const loginLoader = document.getElementById('login-loader');
    const loginBtn = document.getElementById('login-btn');

    errorMsgDiv.textContent = '';
    loginLoader.style.display = 'block';
    loginBtn.querySelector('span').style.opacity = '0.3';
    loginBtn.disabled = true;

    try {
        const res = await fetch('/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email, password })
        });

        const data = await res.json();

        if (res.ok && data.success) {
            document.getElementById('email-input').value = '';
            document.getElementById('password-input').value = '';
            showApp();
        } else {
            errorMsgDiv.textContent = data.error || 'Error al iniciar sesión';
        }
    } catch (err) {
        errorMsgDiv.textContent = 'Error de conexión con el servidor.';
    } finally {
        loginLoader.style.display = 'none';
        loginBtn.querySelector('span').style.opacity = '1';
        loginBtn.disabled = false;
    }
});

// Register Submit
document.getElementById('register-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const email = document.getElementById('register-email').value.trim();
    const password = document.getElementById('register-password').value;
    const errorMsgDiv = document.getElementById('register-error');
    const successMsgDiv = document.getElementById('register-success');
    const loader = document.getElementById('register-loader');
    const btn = document.getElementById('register-btn');

    errorMsgDiv.textContent = '';
    successMsgDiv.textContent = '';
    loader.style.display = 'block';
    btn.querySelector('span').style.opacity = '0.3';
    btn.disabled = true;

    try {
        const res = await fetch('/register', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email, password })
        });

        const data = await res.json();
        if (res.ok && data.success) {
            successMsgDiv.textContent = 'Cuenta creada. Ya puedes iniciar sesión con ese Gmail.';
            document.getElementById('register-email').value = '';
            document.getElementById('register-password').value = '';
        } else {
            errorMsgDiv.textContent = data.error || 'No se pudo crear la cuenta.';
        }
    } catch (err) {
        errorMsgDiv.textContent = 'Error de conexión con el servidor.';
    } finally {
        loader.style.display = 'none';
        btn.querySelector('span').style.opacity = '1';
        btn.disabled = false;
    }
});

// Logout
document.getElementById('logout-btn').addEventListener('click', async () => {
    try {
        await fetch('/logout', { method: 'POST' });
        showLogin();
    } catch (err) {
        console.error('Logout error:', err);
    }
});

// ==========================================================================
// APPLICATION INITIALIZATION
// ==========================================================================
async function initApp() {
    await fetchCharacters();
    await fetchGlobalMemories();
    setupFilters();
    initWelcomeCarousel();
}

async function fetchCharacters() {
    try {
        const res = await fetch('/api/characters');
        if (res.status === 401) {
            showLogin();
            return;
        }
        const data = await res.json();
        state.characters = data.characters || [];
        renderCharacterList(state.characters);
    } catch (err) {
        console.error('Failed to load characters:', err);
    }
}

// Render Sidebar List
function renderCharacterList(chars) {
    const listContainer = document.getElementById('character-list');
    listContainer.innerHTML = '';
    
    if (chars.length === 0) {
        listContainer.innerHTML = '<div class="no-memories">No se encontraron galletas.</div>';
        return;
    }
    
    chars.forEach(char => {
        const card = document.createElement('div');
        card.className = `character-card ${state.selectedCharacterId === char.id ? 'selected' : ''}`;
        card.setAttribute('data-id', char.id);
        card.setAttribute('data-category', char.category);

        const initials = char.name.split(' ').map(n => n[0]).join('').substring(0, 2);
        const avatar = document.createElement('div');
        avatar.className = 'card-avatar';
        avatar.style.backgroundColor = char.color_theme || '#bc8459';

        if (char.image_url) {
            const img = document.createElement('img');
            img.src = char.image_url;
            img.alt = char.name;
            img.loading = 'lazy';
            img.onerror = () => {
                avatar.textContent = initials;
                avatar.style.backgroundColor = char.color_theme || '#bc8459';
            };
            avatar.appendChild(img);
        } else {
            avatar.textContent = initials;
        }

        const details = document.createElement('div');
        details.className = 'card-details';
        details.innerHTML = `
            <h4>${escapeHTML(char.name)}</h4>
            <div class="card-tags">
                <span class="tag tag-rarity ${char.category.toLowerCase()}">${char.category}</span>
                <span class="tag tag-class" style="border-left: 3px solid var(--color-${char.class.toLowerCase()})">
                    ${char.class}
                </span>
            </div>
        `;

        card.appendChild(avatar);
        card.appendChild(details);
        card.addEventListener('click', () => selectCharacter(char.id));
        listContainer.appendChild(card);
    });
}

// ==========================================================================
// SEARCH & FILTER FUNCTIONALITY
// ==========================================================================
function setupFilters() {
    const searchInput = document.getElementById('search-input');
    const rarityFilter = document.getElementById('rarity-filter');
    const classFilter = document.getElementById('class-filter');
    
    const applyFilters = () => {
        const query = searchInput.value.toLowerCase();
        const rarity = rarityFilter.value;
        const combClass = classFilter.value;
        
        const filtered = state.characters.filter(char => {
            const matchesSearch = char.name.toLowerCase().includes(query) || 
                                  char.kingdom.toLowerCase().includes(query);
            const matchesRarity = !rarity || char.category === rarity;
            const matchesClass = !combClass || char.class === combClass;
            
            return matchesSearch && matchesRarity && matchesClass;
        });
        
        renderCharacterList(filtered);
    };
    
    searchInput.addEventListener('input', applyFilters);
    rarityFilter.addEventListener('change', applyFilters);
    classFilter.addEventListener('change', applyFilters);
}

// ==========================================================================
// SELECTION & CHAT FLOW
// ==========================================================================
async function selectCharacter(id) {
    state.selectedCharacterId = id;
    
    // Highlight sidebar card
    document.querySelectorAll('.character-card').forEach(card => {
        if (card.getAttribute('data-id') === id) {
            card.classList.add('selected');
        } else {
            card.classList.remove('selected');
        }
    });
    
    const char = state.characters.find(c => c.id === id);
    if (!char) return;
    
    // Setup Chat View Header
    document.getElementById('current-chat-name').textContent = char.name;
    document.getElementById('current-chat-meta').innerHTML = `
        <span class="tag-rarity ${char.category.toLowerCase()}" style="padding:2px 6px; border-radius:4px">${char.category}</span> &bull; 
        <span style="color: var(--color-${char.class.toLowerCase()})">${char.class}</span> &bull; 
        ${char.kingdom}
    `;
    const initials = char.name.split(' ').map(n => n[0]).join('').substring(0, 2);
    const avatarHeader = document.getElementById('current-chat-avatar');
    avatarHeader.innerHTML = '';
    avatarHeader.style.backgroundColor = 'transparent';
    avatarHeader.style.borderColor = char.color_theme || 'var(--border-gold)';

    if (char.image_url) {
        const img = document.createElement('img');
        img.src = char.image_url;
        img.alt = char.name;
        img.onerror = () => {
            avatarHeader.textContent = initials;
            avatarHeader.style.backgroundColor = char.color_theme || '#bc8459';
            avatarHeader.style.borderColor = char.color_theme || '#bc8459';
        };
        avatarHeader.appendChild(img);
    } else {
        avatarHeader.textContent = initials;
        avatarHeader.style.backgroundColor = char.color_theme || '#bc8459';
    }
    
    // Toggle Panels
    document.getElementById('welcome-view').classList.add('hidden');
    document.getElementById('chat-view').classList.remove('hidden');
    
    document.getElementById('no-detail-view').classList.add('hidden');
    document.getElementById('detail-view').classList.remove('hidden');
    
    // Show active tab
    showTab('tab-dossier');
    document.querySelectorAll('.tab-btn').forEach(btn => {
        if (btn.getAttribute('data-tab') === 'tab-dossier') btn.classList.add('active');
        else btn.classList.remove('active');
    });

    // Populate Dossier
    const combatDetails = classDetails[char.class] || { icon: "🍪", name: char.class, desc: "Clase estándar del reino." };
    document.getElementById('detail-class-icon').textContent = combatDetails.icon;
    document.getElementById('detail-class-name').textContent = combatDetails.name;
    document.getElementById('detail-class-desc').textContent = combatDetails.desc;
    document.getElementById('detail-class-icon').parentElement.parentElement.setAttribute('data-class', char.class);
    document.getElementById('detail-lore').textContent = char.bio;
    
    // Load Chat History
    await fetchChatHistory(id);
    
    // Load Memories
    await fetchCharacterMemories(id);
    
    document.getElementById('chat-input').focus();
}

async function fetchChatHistory(characterId) {
    const chatContainer = document.getElementById('chat-messages-container');
    chatContainer.innerHTML = '<div class="no-memories">Cargando conversación...</div>';
    
    try {
        const res = await fetch(`/api/chat/history?character_id=${characterId}`);
        const data = await res.json();
        
        chatContainer.innerHTML = '';
        const history = data.history || [];
        
        if (history.length === 0) {
            // Add a friendly system intro message
            const char = state.characters.find(c => c.id === characterId);
            chatContainer.innerHTML = `
                <div class="msg-wrapper model">
                    <div class="msg-bubble">
                        <i>Te has adentrado en los dominios de ${escapeHTML(char.name)}. Háblale para iniciar la conversación.</i>
                    </div>
                </div>
            `;
            return;
        }
        
        history.forEach(msg => {
            appendMessageBubble(msg.role, msg.message);
        });
        
        scrollToBottom();
    } catch (err) {
        console.error('Error fetching history:', err);
        chatContainer.innerHTML = '<div class="error-msg">Error al cargar el historial.</div>';
    }
}

function appendMessageBubble(role, text) {
    const chatContainer = document.getElementById('chat-messages-container');
    const wrapper = document.createElement('div');
    wrapper.className = `msg-wrapper ${role}`;
    
    // Escape HTML to prevent XSS, replace newlines with linebreaks
    const cleanText = escapeHTML(text).replace(/\n/g, '<br>');
    
    wrapper.innerHTML = `
        <div class="msg-bubble">
            ${cleanText}
        </div>
    `;
    chatContainer.appendChild(wrapper);
}

function scrollToBottom() {
    const chatContainer = document.getElementById('chat-messages-container');
    chatContainer.scrollTop = chatContainer.scrollHeight;
}

// Close Chat / Return to welcome
document.getElementById('close-chat').addEventListener('click', () => {
    state.selectedCharacterId = null;
    document.getElementById('chat-view').classList.add('hidden');
    document.getElementById('welcome-view').classList.remove('hidden');
    document.getElementById('detail-view').classList.add('hidden');
    document.getElementById('no-detail-view').classList.remove('hidden');
    
    // Deselect card
    document.querySelectorAll('.character-card').forEach(card => card.classList.remove('selected'));
    
    // Refresh global memory book
    fetchGlobalMemories();
});

// Chat Form Submit
document.getElementById('chat-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const input = document.getElementById('chat-input');
    const message = input.value.trim();
    const charId = state.selectedCharacterId;
    
    if (!message || !charId) return;
    
    input.value = '';
    
    // Render user bubble
    appendMessageBubble('user', message);
    scrollToBottom();
    
    // Show typing status
    const char = state.characters.find(c => c.id === charId);
    document.getElementById('typing-cookie-name').textContent = char.name;
    const typingIndicator = document.getElementById('bg-typing-indicator');
    typingIndicator.classList.remove('hidden');
    
    try {
        const res = await fetch('/api/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ character_id: charId, message })
        });
        
        if (res.status === 401) {
            showLogin();
            return;
        }
        
        const data = await res.json();
        
        // Hide typing
        typingIndicator.classList.add('hidden');
        
        if (data.response) {
            appendMessageBubble('model', data.response);
            scrollToBottom();
            
            // Wait slightly and fetch updated memories to show the real-time "learning"
            setTimeout(() => {
                fetchCharacterMemories(charId);
            }, 1000);
        } else {
            appendMessageBubble('model', `*(${char.name} está pensando y aún no responde...)*`);
            scrollToBottom();
        }
    } catch (err) {
        console.error('Chat error:', err);
        typingIndicator.classList.add('hidden');
        appendMessageBubble('model', `*(Se perdió la conexión con ${char.name}, intenta de nuevo)*`);
        scrollToBottom();
    }
});

// ==========================================================================
// MEMORY SYSTEM DISPLAYS
// ==========================================================================
async function fetchCharacterMemories(characterId) {
    const globalList = document.getElementById('local-global-memories');
    const localList = document.getElementById('local-char-memories');
    
    try {
        const res = await fetch(`/api/memory?character_id=${characterId}`);
        const data = await res.json();
        
        const memories = data.memories || { global: {}, local: {} };
        
        // Global facts
        globalList.innerHTML = '';
        const globalKeys = Object.keys(memories.global);
        if (globalKeys.length === 0) {
            globalList.innerHTML = '<li class="empty-memory">No hay memorias globales aún.</li>';
        } else {
            globalKeys.forEach(k => {
                // format key for user readability
                const keyFriendly = k.replace(/_/g, ' ');
                globalList.innerHTML += `<li><strong>${escapeHTML(keyFriendly)}:</strong> ${escapeHTML(memories.global[k])}</li>`;
            });
        }
        
        // Character specific facts
        localList.innerHTML = '';
        const localKeys = Object.keys(memories.local);
        if (localKeys.length === 0) {
            localList.innerHTML = '<li class="empty-memory">No recuerda nada específico todavía. ¡Menciónale tus gustos!</li>';
        } else {
            localKeys.forEach(k => {
                const keyFriendly = k.replace(/_/g, ' ');
                localList.innerHTML += `<li><strong>${escapeHTML(keyFriendly)}:</strong> ${escapeHTML(memories.local[k])}</li>`;
            });
        }
    } catch (err) {
        console.error('Error fetching character memories:', err);
    }
}

async function fetchGlobalMemories() {
    const grid = document.getElementById('global-memories-list');
    
    try {
        const res = await fetch('/api/memory');
        if (res.status === 401) return;
        const data = await res.json();
        const memories = data.memories || {};
        
        grid.innerHTML = '';
        
        let hasFacts = false;
        
        // Loop through all characters' memories and extract
        for (const charId in memories) {
            const charFacts = memories[charId];
            const charName = charId === 'global' ? 'General (Compartido)' : (state.characters.find(c => c.id === charId)?.name || charId);
            
            for (const key in charFacts) {
                hasFacts = true;
                const val = charFacts[key];
                const keyFriendly = key.replace(/_/g, ' ');
                
                const item = document.createElement('div');
                item.className = 'memory-fact-item';
                item.innerHTML = `
                    <span class="fact-title">${escapeHTML(charName)} &bull; ${escapeHTML(keyFriendly)}</span>
                    <span class="fact-desc">${escapeHTML(val)}</span>
                `;
                grid.appendChild(item);
            }
        }
        
        if (!hasFacts) {
            grid.innerHTML = '<div class="no-memories">Ninguna galleta te conoce todavía. ¡Comienza a chatear con ellas!</div>';
        }
    } catch (err) {
        console.error('Error loading global memories:', err);
    }
}

// Clear all histories and memories
document.getElementById('clear-data-btn').addEventListener('click', async () => {
    if (!confirm('¿Estás seguro de que quieres borrar todos los historiales de chat y las memorias del usuario? Esta acción es irreversible.')) {
        return;
    }
    
    try {
        const res = await fetch('/api/clear', { method: 'POST' });
        const data = await res.json();
        
        if (res.ok && data.success) {
            alert('¡El portal ha borrado todas las memorias y registros!');
            // Return to default views
            document.getElementById('close-chat').click();
            fetchGlobalMemories();
        } else {
            alert('Error al borrar los datos.');
        }
    } catch (err) {
        alert('Error al conectar con el servidor.');
    }
});

// ==========================================================================
// DETAILS SIDEBAR TABS SWITCHING
// ==========================================================================
document.querySelectorAll('.tab-btn').forEach(btn => {
    btn.addEventListener('click', (e) => {
        const targetTab = btn.getAttribute('data-tab');
        
        // Set buttons active status
        document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        
        // Show target tab content
        showTab(targetTab);
    });
});

function showTab(tabId) {
    document.querySelectorAll('.tab-content').forEach(tab => {
        if (tab.id === tabId) {
            tab.classList.remove('hidden');
        } else {
            tab.classList.add('hidden');
        }
    });
}

// ==========================================================================
// WELCOME CAROUSEL
// ==========================================================================
function initWelcomeCarousel() {
    const track = document.getElementById('carousel-track');
    track.innerHTML = '';
    
    // Choose a subset of characters for the carousel (Ancient cookies)
    const carouselChars = state.characters.filter(c => c.category === 'Ancient');
    
    carouselChars.forEach(char => {
        const slide = document.createElement('div');
        slide.className = 'carousel-slide';
        
        const initials = char.name.split(' ').map(n => n[0]).join('').substring(0, 2);
        
        slide.innerHTML = `
            <div class="slide-avatar" style="background-color: ${char.color_theme}">
                ${initials}
            </div>
            <h4>${escapeHTML(char.name)}</h4>
            <p>${escapeHTML(char.description)}</p>
        `;
        
        // Click on slide to select character directly
        slide.addEventListener('click', () => selectCharacter(char.id));
        track.appendChild(slide);
    });
    
    state.carouselIndex = 0;
    updateCarouselPosition();
    
    // Set auto slide interval
    stopCarousel();
    state.carouselInterval = setInterval(() => {
        moveCarousel(1, carouselChars.length);
    }, 4500);
}

function updateCarouselPosition() {
    const track = document.getElementById('carousel-track');
    track.style.transform = `translateX(-${state.carouselIndex * 100}%)`;
}

function moveCarousel(direction, length) {
    if (length === 0) return;
    state.carouselIndex = (state.carouselIndex + direction + length) % length;
    updateCarouselPosition();
}

function stopCarousel() {
    if (state.carouselInterval) {
        clearInterval(state.carouselInterval);
        state.carouselInterval = null;
    }
}

document.getElementById('prev-slide').addEventListener('click', () => {
    const length = state.characters.filter(c => c.category === 'Ancient').length;
    stopCarousel();
    moveCarousel(-1, length);
});

document.getElementById('next-slide').addEventListener('click', () => {
    const length = state.characters.filter(c => c.category === 'Ancient').length;
    stopCarousel();
    moveCarousel(1, length);
});

// On load check authentication
window.addEventListener('DOMContentLoaded', checkAuthStatus);
