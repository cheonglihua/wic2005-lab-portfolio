"""OpenAPI 3 contract for the midterm inventory API."""

def document(vlan_range):
    def ref(name):
        return {'$ref': '#/components/schemas/' + name}
    def obj(props, required=()):
        schema = {'type':'object','properties':props}
        if required:
            schema['required'] = list(required)
        return schema
    string = {'type':'string'}
    integer = {'type':'integer'}
    device = {'name':{'type':'string','pattern':'^[a-z0-9-]{3,32}$'},'role':{'type':'string','enum':['core','distribution','access','edge','wireless']},'ip':{'type':'string','format':'ipv4'},'model':string}
    schemas = {
        'Device':obj(device, ('name','role','ip')),
        'DevicePatch':obj({k:v for k,v in device.items() if k != 'name'}),
        'VLAN':obj({'id':{'type':'integer','minimum':vlan_range[0],'maximum':vlan_range[1]},'name':string},('id','name')),
        'Error':obj({'error':string},('error',)),
        'Health':obj({'status':string},('status',)),
        'Identity':obj({'student':string,'course':string,'site':string},('student','course','site')),
        'Proof':obj({'nonce':string,'proof':{'type':'string','pattern':'^[a-f0-9]{64}$'}},('nonce','proof')),
        'Login':obj({'username':string,'password':string},('username','password')),
        'Token':obj({'token':string,'token_type':{'type':'string','enum':['Bearer']}},('token','token_type')),
        'TTL':obj({'seconds':{'type':'integer','minimum':0}},('seconds',)),
    }
    for name in ('Device','VLAN'):
        schemas[name+'Page']=obj({'items':{'type':'array','items':ref(name)},'total':integer,'limit':integer,'offset':integer},('items','total','limit','offset'))
    def param(name, where, schema, required=False):
        return {'name':name,'in':where,'required':required,'schema':schema}
    paging=[param('limit','query',{'type':'integer','minimum':1,'maximum':100,'default':10}),param('offset','query',{'type':'integer','minimum':0,'default':0})]
    name=[param('name','path',string,True)]
    def response(code, schema):
        r={'description':{200:'OK',201:'Created',204:'No content',400:'Bad request',401:'Unauthorized',404:'Not found',409:'Conflict',422:'Invalid input',429:'Rate limit exceeded'}[code], 'headers':{'X-Student-Id':{'schema':string}}}
        if code==429: r['headers']['Retry-After']={'schema':{'type':'integer','minimum':1}}
        if schema: r['content']={'application/json':{'schema':ref(schema) if isinstance(schema,str) else schema}}
        return r
    def op(summary, success=200, schema=None, errors=(), auth=False, body=None, params=()):
        result={'summary':summary,'security':[{'bearerAuth':[]}] if auth else [],'responses':{str(success):response(success,schema)}}
        for code in sorted(set(errors)|{429}|({401} if auth else set())): result['responses'][str(code)]=response(code,'Error')
        if body: result['requestBody']={'required':True,'content':{'application/json':{'schema':ref(body)}}}
        if params: result['parameters']=list(params)
        return result
    paths={
        '/health':{'get':op('Check health',schema='Health')},
        '/whoami':{'get':op('Identify student and site',schema='Identity')},
        '/proof':{'get':op('Prove identity with SHA-256',schema='Proof',errors=(400,),params=[param('nonce','query',string,True)])},
        '/auth/login':{'post':op('Issue a new bearer token',schema='Token',errors=(401,),body='Login')},
        '/devices':{'get':op('List devices',schema='DevicePage',errors=(400,),params=paging),'post':op('Create device; replay same key for ten minutes',201,'Device',(400,409,422),True,'Device',[param('Idempotency-Key','header',string)])},
        '/devices/{name}':{'get':op('Get device',schema='Device',errors=(404,),params=name),'patch':op('Update device',schema='Device',errors=(404,422),auth=True,body='DevicePatch',params=name),'delete':op('Delete device',204,errors=(404,),auth=True,params=name)},
        '/vlans':{'get':op('List VLANs',schema='VLANPage',errors=(400,),params=paging),'post':op('Create VLAN',201,'VLAN',(400,409,422),True,'VLAN')},
        '/lab/reset':{'post':op('Restore seed inventory',schema='Health',auth=True)},
        '/lab/token-ttl':{'post':op('Set token age limit in seconds',schema='TTL',errors=(400,422),auth=True,body='TTL')},
        '/openapi.json':{'get':op('Read OpenAPI specification',schema={'type':'object'})},
    }
    return {'openapi':'3.0.3','info':{'title':'WIC2005 Inventory API','version':'1.0.0','description':'Public reads and authenticated writes. Maximum ten requests per rolling second.'},'servers':[{'url':'/api/v1'}],'paths':paths,'components':{'schemas':schemas,'securitySchemes':{'bearerAuth':{'type':'http','scheme':'bearer'}}}}
