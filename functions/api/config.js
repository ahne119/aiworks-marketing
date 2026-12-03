export function onRequestGet({env}) {
 const url=env.SUPABASE_URL||'', key=env.SUPABASE_PUBLISHABLE_KEY||'';
 // Never expose service role or secret credentials.
 if(!/^https:\/\/[a-z0-9-]+\.supabase\.co$/.test(url)||!key.startsWith('sb_publishable_')) return Response.json({configured:false},{headers:{'Cache-Control':'no-store'}});
 return Response.json({configured:true,url,key},{headers:{'Cache-Control':'no-store'}});
}
