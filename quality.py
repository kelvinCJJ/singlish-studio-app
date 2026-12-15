"""Conservative detection of clear decoder repetition, not a confidence score."""
import re,zlib

def repeated(text):
    tokens=re.findall(r"[\w']+",text.lower())
    if re.search(r'(\w{1,4})\1{12,}',text.lower()):
        return True
    for width in range(1,9):
        for index in range(max(0,len(tokens)-width*6+1)):
            pattern=tokens[index:index+width]
            count=1
            while tokens[index+count*width:index+(count+1)*width]==pattern:
                count+=1
            if count>=6 and count*width>=24:
                return True
    data=text.encode()
    return len(tokens)>140 or (len(tokens)>80 and len(data)/max(1,len(zlib.compress(data)))>3.2)
