// Lit la liste des projets (ITEMS) dans index.html et l'écrit en JSON sur la sortie standard.
const fs=require("fs"),vm=require("vm"),path=require("path");
const html=fs.readFileSync(path.join(__dirname,"..","index.html"),"utf8");
const a=html.indexOf("const FMTS"),b=html.indexOf("const hasF");
const code=html.slice(a,b).replace(/^const /gm,"var ");
const ctx={};vm.createContext(ctx);vm.runInContext(code,ctx);
process.stdout.write(JSON.stringify({items:ctx.ITEMS,fmts:ctx.FMTS}));
