import java.nio.file.*;
import java.io.*;
import javax.xml.XMLConstants;
import javax.xml.parsers.SAXParserFactory;
import javax.xml.transform.Source;
import javax.xml.transform.sax.SAXSource;
import javax.xml.validation.*;
import org.xml.sax.*;

/** Independent JDK grammar probe only; does not qualify WSDL component semantics. */
class WsdlGrammarProbe {
    static SAXSource source(Path path) throws Exception {
        var factory = SAXParserFactory.newInstance();
        factory.setNamespaceAware(true);
        var reader = factory.newSAXParser().getXMLReader();
        reader.setFeature("http://xml.org/sax/features/external-general-entities", false);
        reader.setFeature("http://xml.org/sax/features/external-parameter-entities", false);
        reader.setFeature("http://apache.org/xml/features/nonvalidating/load-external-dtd", false);
        reader.setEntityResolver((publicId, systemId) -> { throw new SAXException("External entity refused"); });
        var input = new InputSource(new ByteArrayInputStream(Files.readAllBytes(path)));
        input.setSystemId(path.toUri().toString());
        return new SAXSource(reader, input);
    }
    public static void main(String[] args) throws Exception {
        if (args.length < 6 || args.length > 35) throw new IllegalArgumentException("Five grammars and bounded inputs required");
        var factory = SchemaFactory.newInstance(XMLConstants.W3C_XML_SCHEMA_NS_URI);
        factory.setFeature(XMLConstants.FEATURE_SECURE_PROCESSING, true);
        factory.setProperty(XMLConstants.ACCESS_EXTERNAL_DTD, "");
        factory.setProperty(XMLConstants.ACCESS_EXTERNAL_SCHEMA, "");
        factory.setResourceResolver((type, namespace, publicId, systemId, baseURI) -> {
            throw new IllegalArgumentException("Unlisted schema resolution refused: " + systemId);
        });
        Source[] grammars = {source(Path.of(args[0])), source(Path.of(args[1])), source(Path.of(args[2])), source(Path.of(args[3])), source(Path.of(args[4]))};
        var schema = factory.newSchema(grammars);
        System.out.println("JAVA\t"+System.getProperty("java.version"));
        for (int i = 5; i < args.length; i++) {
            var path = Path.of(args[i]);
            var validator = schema.newValidator();
            validator.setProperty(XMLConstants.ACCESS_EXTERNAL_DTD, "");
            validator.setProperty(XMLConstants.ACCESS_EXTERNAL_SCHEMA, "");
            try {
                validator.validate(source(path));
                System.out.println(path.getFileName()+"\tGRAMMAR_VALID");
            } catch (SAXException error) {
                System.out.println(path.getFileName()+"\tGRAMMAR_INVALID\t"+error.getMessage().replace('\n',' ').replace('\t',' '));
            }
        }
    }
}
