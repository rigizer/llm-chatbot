const config = JSON.parse(sessionStorage.getItem('chatConfig'));
if (!config) location.replace('/setup.html');
else startChat(config);

function startChat(config) {
  const $ = selector => document.querySelector(selector);
  const log = $('#chat-preview');
  const input = $('#chat-input');
  const send = $('#send-button');
  const turns = [];
  let busy = false;

  $('#name').textContent = config.partner_name;
  $('#names').textContent = config.my_name + ' ♥ ' + config.partner_name;
  $('#story').textContent = config.relationship_desc || '오늘부터 시작하는 우리 이야기';
  $('#me').textContent = config.my_personality || config.my_name;
  $('#partner').textContent = config.partner_personality || config.partner_name;

  function append(parent, tag, text, className) {
    const node = document.createElement(tag);
    node.textContent = text;
    if (className) node.className = className;
    parent.append(node);
    return node;
  }

  function evidence(parent, sources) {
    if (!sources?.length) return;
    const details = append(parent, 'details', '');
    append(details, 'summary', '우리의 기억 · ' + sources.length);
    for (const {title, source, excerpt} of sources) {
      if (/^https:\/\//i.test(source)) {
        const link = append(details, 'a', title + ' ↗');
        link.href = source;
        link.target = '_blank';
        link.rel = 'noopener noreferrer';
      } else {
        append(details, 'b', title);
      }
      append(details, 'p', excerpt.split(/대화 예시\s*[：:]/)[0].trim());
    }
    details.ontoggle = () => {
      if (details.open) details.scrollIntoView({block: 'nearest'});
    };
  }

  function bubble(role, content) {
    const row = append(log, 'div', '', role);
    append(row, 'div', content, 'bubble');
    log.scrollTop = log.scrollHeight;
    return row;
  }

  bubble('assistant', config.lore
    ? '방금 사진 정리하다가 네 생각 났어.\n우리 처음 만났을 때 사진도 있더라 ㅎㅎ'
    : '안녕, 나 ' + config.partner_name + '야!\n오늘은 어떻게 보냈어?');

  function update() {
    input.style.height = 'auto';
    input.style.height = input.scrollHeight + 'px';
    send.disabled = busy || !input.value.trim();
  }
  input.oninput = update;
  input.onkeydown = event => {
    if (event.key === 'Enter' && !event.shiftKey && !event.isComposing && event.keyCode !== 229) {
      event.preventDefault();
      $('form').requestSubmit();
    }
  };
  for (const button of document.querySelectorAll('#starters button')) {
    button.onclick = () => {
      input.value = button.textContent;
      $('form').requestSubmit();
    };
  }

  $('form').onsubmit = async event => {
    event.preventDefault();
    const text = input.value.trim();
    if (busy || !text) return;
    busy = true;
    $('#starters').hidden = true;
    $('.error')?.remove();
    input.value = '';
    input.readOnly = true;
    update();
    const question = bubble('user', text);
    const answer = bubble('assistant', '답장 작성 중…');
    try {
      const response = await fetch('/chat', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({config, history: turns.slice(-12), user_input: text}),
        signal: AbortSignal.timeout(90000)
      });
      if (!response.ok) throw new Error();
      const data = await response.json();
      answer.firstChild.textContent = data.reply;
      evidence(answer, data.sources);
      $('#mode').textContent = data.mode === 'demo' ? '데모' : 'AI 대화';
      turns.push({role: 'user', content: text}, {role: 'assistant', content: data.reply});
    } catch {
      question.remove();
      answer.remove();
      append(log, 'p', '답장을 받지 못했어요. 잠시 후 다시 보내 주세요.', 'error');
      input.value = text;
    } finally {
      busy = false;
      input.readOnly = false;
      update();
      input.focus();
      log.scrollTop = log.scrollHeight;
    }
  };
}
