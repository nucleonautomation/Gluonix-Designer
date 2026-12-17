// Read and write disposable projects through the same inert parser as Designer.
const {execFileSync} = require('node:child_process');
const path = require('node:path');
function project(file, script, input) {
  return execFileSync(process.env.PYTHON || 'python', ['-B','-c',
    'import json,sys; from Lib.L_Project import Read_Project,Save_Project; '+script,file],
    {cwd:path.resolve(__dirname,'..'),windowsHide:true,encoding:'utf8',input,env:{...process.env,PYTHONUTF8:'1'}});
}
exports.readProject=file=>JSON.parse(project(file,'print(json.dumps(Read_Project(sys.argv[1])))'));
exports.writeProject=(file,document)=>project(file,'Save_Project(json.load(sys.stdin),sys.argv[1])',JSON.stringify(document));
