const el=id=>document.getElementById(id);
async function request(path,data){const r=await fetch(path,data===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});const result=await r.json();if(!r.ok)throw Error(result.error);return result;}
function render(resources){el('count').textContent=resources.length;for(const key of ['cpu','ram'])el(key).textContent=resources.reduce((sum,r)=>sum+r[key],0);el('resources').replaceChildren(...resources.map(r=>{const d=document.createElement('div');d.className='resource';d.textContent=`${r.kind} · ${r.name} | CPU ${r.cpu} · RAM ${r.ram} | dependencies: ${r.depends.join(', ')||'none'}`;return d;}));}
async function refresh(){const s=await request('/api/state');render(s.resources);el('history').replaceChildren(...s.history.map(([id,date])=>{const b=document.createElement('button');b.textContent=`Restore #${id} · ${date}`;b.onclick=()=>execute('rollback',{id});return b;}));}
let approval = null;
async function execute(action,data){try{if(action==='apply'){if(!approval)throw Error('Preview a plan first');if(!confirm('Approve simulated infrastructure changes?'))return;data.approval=approval;} const r=await request('/api/'+action,data);approval=action==='plan'?r.approval:null;el('changes').textContent=r.changes.map(c=>`${c.action.toUpperCase()} ${c.name}`).join('\n')||'No resources';el('status').textContent=action==='plan'?'Preview only; saved state unchanged.':'Simulated state saved.';if(action!=='plan')await refresh();}catch(e){el('status').textContent=e.message;}}
for(const action of ['plan','apply'])el(action).onclick=()=>execute(action,{source:el('source').value});refresh().catch(e=>el('status').textContent=e.message);

el('export').onclick = () => {
    const url = URL.createObjectURL(new Blob([el('source').value], {type: 'text/plain'}));
    const link = document.createElement('a');
    link.href = url;
    link.download = 'infrastructure.iac';
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
};
async function inspect(action, data, output) {
    try {
        const result = await request('/api/' + action, data);
        el(output).textContent = JSON.stringify(result, null, 2);
    } catch (error) {
        el(output).textContent = error.message;
    }
}
el('analyze').onclick = () => inspect('analyze', {
    source: el('source').value,
    cpu_limit: el('cpuLimit').value,
    ram_limit: el('ramLimit').value
}, 'analysisOutput');
el('failure').onclick = () => inspect('failure', {
    source: el('source').value,
    failed: el('failed').value
}, 'failureOutput');
el('networks').onclick = () => inspect('networks', {
    first: el('first').value,
    second: el('second').value
}, 'networkOutput');
el('login').onclick = async () => {
    try {
        await request('/api/login', {password: el('password').value});
        el('password').value = '';
        await refresh();
        el('status').textContent = 'Authenticated';
    } catch (error) { el('status').textContent = error.message; }
};
el('logout').onclick = async () => {
    try {
        await request('/api/logout', {});
        render([]);
        el('history').replaceChildren();
        for (const id of ['changes','securityOutput','analysisOutput','failureOutput','networkOutput']) el(id).textContent = '';
        el('status').textContent = 'Logged out';
    } catch (error) { el('status').textContent = error.message; }
};
for (const action of ['audit','topology']) el(action).onclick = () => inspect(action, undefined, 'securityOutput');
async function refreshDrafts() {
    const drafts = await request('/api/drafts');
    el('draftList').replaceChildren(...drafts.map(draft => {
        const row = document.createElement('div');
        row.className = 'resource';
        const label = document.createElement('strong');
        label.textContent = draft.name + ' · ' + draft.updated;
        const load = document.createElement('button');
        load.textContent = 'Load into editor';
        load.onclick = () => {
            el('source').value = draft.source;
            el('draftName').value = draft.name;
            el('draftStatus').textContent = 'Draft loaded; not deployed.';
        };
        const remove = document.createElement('button');
        remove.textContent = 'Delete draft';
        remove.onclick = async () => {
            if (!confirm('Delete draft ' + draft.name + '?')) return;
            try {
                await request('/api/draft/delete', {name: draft.name});
                await refreshDrafts();
            } catch (error) { el('draftStatus').textContent = error.message; }
        };
        row.append(label, load, remove);
        return row;
    }));
}
el('loadDrafts').onclick = () => refreshDrafts().catch(error => el('draftStatus').textContent = error.message);
el('saveDraft').onclick = async () => {
    try {
        await request('/api/draft/save', {name: el('draftName').value, source: el('source').value});
        await refreshDrafts();
        el('draftStatus').textContent = 'Validated draft saved.';
    } catch (error) { el('draftStatus').textContent = error.message; }
};
el('inspectGraph').onclick = async () => {
    try {
        const result = await request('/api/inspect', {source: el('source').value});
        el('graphNodes').replaceChildren(...result.graph.nodes.map(node => {
            const item = document.createElement('div');
            item.className = 'resource';
            item.textContent = `Level ${node.level} · ${node.name} (${node.kind}) · ${node.transitive_dependents.length} affected dependents`;
            return item;
        }));
        el('graphOutput').textContent = JSON.stringify(result, null, 2);
    } catch (error) { el('graphOutput').textContent = error.message; }
};
el('logout').addEventListener('click', () => {
    for (const id of ['draftList', 'graphNodes', 'graphOutput', 'draftStatus']) el(id).replaceChildren();
});

el('diagnostics').onclick=()=>inspect('diagnostics',undefined,'diagnosticOutput');

el('drift').onclick=()=>inspect('drift',{source:el('source').value},'driftOutput');
el('logout').addEventListener('click',()=>el('driftOutput').textContent='');
el('schedule').onclick = () => inspect('schedule', {
    source: el('source').value,
    cpu: Number(el('cpuLimit').value),
    ram: Number(el('ramLimit').value)
}, 'scheduleOutput');
el('packet').onclick = () => {
    try {
        const rules = JSON.parse(el('packetRules').value);
        inspect('packet', {
            source: el('source').value,
            from: el('packetFrom').value,
            to: el('packetTo').value,
            protocol: el('packetProtocol').value,
            port: Number(el('packetPort').value),
            rules
        }, 'packetOutput');
    } catch (error) {
        el('packetOutput').textContent = error.message;
    }
};
el('subnet').onclick = () => inspect('subnet', {
    cidr: el('subnetCidr').value,
    requested: Number(el('subnetCount').value)
}, 'subnetOutput');
el('revisionCompare').onclick = () => inspect('revision/compare', {
    first: Number(el('revisionFirst').value),
    second: Number(el('revisionSecond').value)
}, 'revisionOutput');
el('revisionExport').onclick = async () => {
    try {
        const result = await request('/api/revision/export', {revision: Number(el('revisionSecond').value)});
        el('source').value = result.source;
        approval = null;
        el('revisionOutput').textContent = 'Revision loaded into editor; preview before applying.';
    } catch (error) {
        el('revisionOutput').textContent = error.message;
    }
};
el('logout').addEventListener('click', () => {
    for (const id of ['scheduleOutput','packetOutput','subnetOutput','revisionOutput','diagnosticOutput']) {
        el(id).textContent = '';
    }
    approval = null;
});
el('archiveExport').onclick = async () => {
    try {
        const archive = await request('/api/archive');
        el('archiveInput').value = JSON.stringify(archive, null, 2);
        el('archiveOutput').textContent = 'Archive ready to copy and save locally.';
    } catch (error) {
        el('archiveOutput').textContent = error.message;
    }
};
for (const [id, action] of [['archivePreview','preview'],['archiveImport','import']]) {
    el(id).onclick = () => {
        try {
            inspect('archive/' + action, {archive: JSON.parse(el('archiveInput').value)}, 'archiveOutput');
        } catch (error) {
            el('archiveOutput').textContent = error.message;
        }
    };
}
el('logout').addEventListener('click', () => {
    el('archiveInput').value = '';
    el('archiveOutput').textContent = '';
});

el('resilience').onclick = () => inspect('resilience', {source: el('source').value, critical: el('criticalResource').value}, 'resilienceOutput');
el('logout').addEventListener('click', () => { el('resilienceOutput').textContent = ''; });

el('maintenance').onclick = () => {
    const selected = el('maintenanceNames').value.split(',').map(name => name.trim()).filter(Boolean);
    inspect('maintenance', {source: el('source').value, selected}, 'maintenanceOutput');
};
el('logout').addEventListener('click', () => {
    el('maintenanceOutput').textContent = '';
});

el('criticalPath').onclick = () => {
    try {
        inspect('critical-path', {source: el('source').value, durations: JSON.parse(el('taskOverrides').value), default: Number(el('taskDuration').value)}, 'criticalPathOutput');
    } catch (error) {
        el('criticalPathOutput').textContent = error.message;
    }
};
el('logout').addEventListener('click', () => { el('criticalPathOutput').textContent = ''; });

el('queuePreview').onclick = () => {
    try {
        inspect('execution-queue', {source: el('source').value, durations: JSON.parse(el('taskOverrides').value), default: Number(el('taskDuration').value), workers: Number(el('queueWorkers').value)}, 'queueOutput');
    } catch (error) {
        el('queueOutput').textContent = error.message;
    }
};
el('logout').addEventListener('click', () => { el('queueOutput').textContent = ''; });
