-- Long inventories are more readable as entries than as narrow four-column tables.
function Table(t)
  local rows = {}
  for _, b in ipairs(t.bodies) do
    for _, r in ipairs(b.body) do table.insert(rows, r) end
  end
  local has_long_math = false
  for _,r in ipairs(rows) do
    for _,c in ipairs(r.cells) do
      for _,b in ipairs(c.contents) do
        pandoc.walk_block(b,{Math=function(m) if #m.text>18 then has_long_math=true end end})
      end
    end
  end
  if not has_long_math then return nil end
  local labels = {}
  if #t.head.rows > 0 then
    for _, c in ipairs(t.head.rows[1].cells) do
      table.insert(labels, pandoc.utils.stringify(c.contents))
    end
  end
  local result = pandoc.List()
  for _, r in ipairs(rows) do
    for i,c in ipairs(r.cells) do
      local prefix = pandoc.Strong(pandoc.Inlines({pandoc.Str(labels[i] or tostring(i)),pandoc.Str(':')}))
      local first = true
      for _, b in ipairs(c.contents) do
        if b.t == 'Plain' or b.t == 'Para' then
          local content = pandoc.Inlines({})
          if first then content:insert(prefix); content:insert(pandoc.Space()) end
          content:extend(b.content)
          result:insert(pandoc.Para(content))
        else result:insert(b) end
        first = false
      end
    end
    result:insert(pandoc.RawBlock('latex','\\vspace{3pt}'))
  end
  return result
end

function Code(c)
  c.text=string.gsub(string.gsub(c.text,'–','-'),'—','-')
  if string.find(c.text,'[\128-\255]') then
    return pandoc.Str(string.gsub(c.text,'𝜕','∂'))
  end
  for _,d in ipairs({'!','|','+'}) do
    if not string.find(c.text,d,1,true) then
      return pandoc.RawInline('latex','{\\small\\ttfamily\\path'..d..c.text..d..'}')
    end
  end
end

function Str(s)
  if string.find(s.text,'∈',1,true) then
    local out=pandoc.Inlines({})
    local start=1
    while true do
      local a,b=string.find(s.text,'∈',start,true)
      if not a then out:insert(pandoc.Str(string.sub(s.text,start))); break end
      out:insert(pandoc.Str(string.sub(s.text,start,a-1)))
      out:insert(pandoc.Math('InlineMath','\\in'))
      start=b+1
    end
    return out
  end
end
